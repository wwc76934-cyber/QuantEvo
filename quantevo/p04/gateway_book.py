"""P04 fault-isolated SQLite budget reservation & accounting book (Track A / T02).

Key fixes over P03 `quantevo/gateway/reserve.py`:
1. Explicit 8-class fault taxonomy distinguishing fatal global errors from recoverable local/transient faults:
   - `single_conn_error`: single request connect/reset failure (isolated to run; trips cooldown only if repeated across runs)
   - `transient_unavailable`: HTTP 500/502/503/504 (bounded retryable only if request confirmed unbilled)
   - `local_rate_limit`: HTTP 429 (cooldown backoff, NOT permanent global circuit breaker)
   - `request_timeout`: upstream timeout after dispatch (conservatively billed as `uncertain`, never retried blindly)
   - `insufficient_balance`: HTTP 402 (HARD global fatal breaker)
   - `auth_error`: HTTP 401/403 from upstream (HARD global fatal breaker)
   - `sent_usage_unknown`: HTTP 200 missing/invalid usage or mid-stream drop (conservatively billed at upper bound, run-isolated)
   - `global_budget_exhausted`: hard global/stage cap hit (HARD stop)
2. Atomic SQLite `BEGIN IMMEDIATE` reservation with block-level caps, duplicate/idempotency detection,
   and clean post-restart recovery of expired pending rows.
"""
from __future__ import annotations

import math
import sqlite3
import time
from contextlib import closing, contextmanager
from pathlib import Path

FAULT_TYPES = (
    "none",
    "single_conn_error",
    "transient_unavailable",
    "local_rate_limit",
    "request_timeout",
    "insufficient_balance",
    "auth_error",
    "sent_usage_unknown",
    "global_budget_exhausted",
)

FATAL_GLOBAL_FAULTS = frozenset({"insufficient_balance", "auth_error", "global_budget_exhausted"})
CONSERVATIVE_BILLED_FAULTS = frozenset({"request_timeout", "sent_usage_unknown", "single_conn_error"})
TRANSIENT_COOLDOWN_FAULTS = frozenset({"single_conn_error", "transient_unavailable", "local_rate_limit"})


def classify_fault(
    status: int,
    usage: dict | None,
    *,
    limits: dict,
    exc_name: str = "",
    sent_to_upstream: bool = True,
    headers_received: bool = False,
) -> tuple[str, str]:
    """Return `(book_state, fault_type)` for an upstream attempt.

    Conservative billing invariant:
    - If a request was sent to upstream and failed with timeout / disconnect / missing usage,
      it MUST be settled as `uncertain` (keeping the upper-bound cost reservation), NEVER zeroed.
    - Only confirmed 4xx/5xx upstream responses that return an explicit HTTP error body without
      completing generation (e.g., 401/402/403/429/500/502/503/504 before headers of 200)
      or pre-connect refusal (`ConnectionRefusedError` before TCP connect) are zero-billed.
    """
    usage = usage or {}
    if status == 402:
        return "blocked_fatal", "insufficient_balance"
    if status in (401, 403):
        return "blocked_fatal", "auth_error"
    if status == 429:
        return "rate_limited", "local_rate_limit"
    if status in (500, 502, 503, 504):
        return "transient_error", "transient_unavailable"
    if status == 200:
        pt = usage.get("prompt_tokens")
        ct = usage.get("completion_tokens")
        tot = usage.get("total_tokens")
        valid_usage = (
            type(pt) is int
            and type(ct) is int
            and 0 < pt <= limits["context"]
            and 0 <= ct <= limits["output"]
            and tot == pt + ct
        )
        if valid_usage:
            return "settled", "none"
        return "uncertain", "sent_usage_unknown"
    # Transport / timeout / disconnect errors (status == 599 or 0)
    exc_low = exc_name.lower()
    if "timeout" in exc_low or "timed out" in exc_low:
        return "uncertain", "request_timeout"
    if not sent_to_upstream or ("connectionrefused" in exc_low and not headers_received):
        return "conn_error_unbilled", "single_conn_error"
    if headers_received:
        return "uncertain", "sent_usage_unknown"
    return "uncertain", "single_conn_error"


class BookV2:
    """Authoritative SQLite reservation book for P04 (amounts in millionths of CNY)."""

    def __init__(
        self,
        path: Path | str,
        limits: dict,
        *,
        stage_cap_cny: float,
        price_input: float = 4.5,
        price_output: float = 7.0,
        cooldown_threshold: int = 3,
        cooldown_window_s: float = 120.0,
        cooldown_duration_s: float = 15.0,
    ):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.limits = limits
        self.stage_cap_micro = math.floor(stage_cap_cny * 1_000_000)
        self.price_input = float(price_input)
        self.price_output = float(price_output)
        self.cooldown_threshold = int(cooldown_threshold)
        self.cooldown_window_s = float(cooldown_window_s)
        self.cooldown_duration_s = float(cooldown_duration_s)
        with self.tx() as db:
            db.execute(
                """CREATE TABLE IF NOT EXISTS calls (
                    id INTEGER PRIMARY KEY,
                    run TEXT NOT NULL,
                    task TEXT NOT NULL,
                    block TEXT NOT NULL,
                    idempotency_key TEXT UNIQUE,
                    cost INTEGER NOT NULL,
                    tokens INTEGER NOT NULL,
                    state TEXT NOT NULL,
                    fault_type TEXT NOT NULL,
                    status INTEGER DEFAULT 0,
                    ts REAL NOT NULL,
                    deadline REAL NOT NULL,
                    settled_ts REAL
                )"""
            )
            db.execute(
                """CREATE TABLE IF NOT EXISTS breaker_state (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL,
                    updated_ts REAL NOT NULL
                )"""
            )

    @contextmanager
    def tx(self):
        with closing(sqlite3.connect(self.path, timeout=15.0)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            yield db

    def reservation_bound(self) -> tuple[int, int]:
        tokens = int(self.limits["context"]) + int(self.limits["output"])
        amount = math.ceil(self.limits["context"] * self.price_input + self.limits["output"] * self.price_output)
        return amount, tokens

    def recover_after_restart(self, now: float | None = None) -> dict:
        """Mark any abandoned pending rows whose deadline passed as `uncertain` (conservative billing)."""
        now = time.time() if now is None else now
        with self.tx() as db:
            cur = db.execute(
                "UPDATE calls SET state='uncertain', fault_type='request_timeout', settled_ts=? "
                "WHERE state='pending' AND deadline<?",
                (now, now),
            )
            expired = cur.rowcount
            still_pending = db.execute("SELECT count(*) FROM calls WHERE state='pending'").fetchone()[0]
        return {"expired_marked_uncertain": expired, "still_pending": still_pending}

    def get_fatal_breaker(self) -> str | None:
        with self.tx() as db:
            row = db.execute("SELECT value FROM breaker_state WHERE key='fatal'").fetchone()
            return row[0] if row else None

    def get_cooldown_until(self) -> float:
        with self.tx() as db:
            row = db.execute("SELECT value FROM breaker_state WHERE key='cooldown_until'").fetchone()
            return float(row[0]) if row else 0.0

    def check_duplicate(self, idempotency_key: str | None) -> dict | None:
        if not idempotency_key:
            return None
        with self.tx() as db:
            row = db.execute(
                "SELECT id, run, state, fault_type, cost, tokens, status FROM calls WHERE idempotency_key=?",
                (idempotency_key,),
            ).fetchone()
            if not row:
                return None
            return {
                "ticket": row[0],
                "run": row[1],
                "state": row[2],
                "fault_type": row[3],
                "cost_micro": row[4],
                "tokens": row[5],
                "status": row[6],
            }

    def reserve(
        self,
        run: str,
        task: str,
        deadline: float,
        *,
        block: str = "default",
        idempotency_key: str | None = None,
        now: float | None = None,
    ) -> int:
        now = time.time() if now is None else now
        amount, tokens = self.reservation_bound()
        with self.tx() as db:
            # Expire stale pending rows conservatively without tripping global fatal breaker.
            db.execute(
                "UPDATE calls SET state='uncertain', fault_type='request_timeout', settled_ts=? "
                "WHERE state='pending' AND deadline<?",
                (now, now),
            )
            # Duplicate request protection
            if idempotency_key:
                dup = db.execute("SELECT id, state FROM calls WHERE idempotency_key=?", (idempotency_key,)).fetchone()
                if dup:
                    raise ValueError(f"duplicate_request:{dup[0]}:{dup[1]}")
            if now >= deadline:
                raise ValueError("deadline_exceeded")
            fatal = db.execute("SELECT value FROM breaker_state WHERE key='fatal'").fetchone()
            if fatal:
                raise ValueError(f"fatal_breaker:{fatal[0]}")
            cd = db.execute("SELECT value FROM breaker_state WHERE key='cooldown_until'").fetchone()
            if cd and float(cd[0]) > now:
                wait_s = round(float(cd[0]) - now, 2)
                raise ValueError(f"transient_cooldown:{wait_s}s")

            # Enforce run, block, task, and global caps atomically.
            # Unbilled explicit transient HTTP rejections (`rate_limited`, `transient_error`, `conn_error_unbilled`)
            # carry cost=0 and tokens=0 and do NOT consume the successful call budget, though they are logged.
            scopes = [
                ("run", run, self.limits["run"]),
                ("block", block, self.limits.get("block")),
                ("task", task, self.limits["task"]),
                ("global", None, self.limits["global"]),
            ]
            for kind, ident, cap in scopes:
                if not cap:
                    continue
                where = "WHERE state NOT IN ('rate_limited','transient_error','conn_error_unbilled')"
                params: tuple = ()
                if ident is not None:
                    where += f" AND {kind}=?"
                    params = (ident,)
                n, c, t = db.execute(
                    f"SELECT count(*), coalesce(sum(cost),0), coalesce(sum(tokens),0) FROM calls {where}",
                    params,
                ).fetchone()
                cap_micro = round(cap["cny"] * 1_000_000)
                if kind == "global":
                    cap_micro = min(self.stage_cap_micro, cap_micro)
                if n >= cap["calls"] or t + tokens > cap["tokens"] or c + amount > cap_micro:
                    if kind == "global":
                        db.execute(
                            "INSERT OR REPLACE INTO breaker_state(key,value,updated_ts) VALUES('fatal','global_budget_exhausted',?)",
                            (now,),
                        )
                        raise ValueError("global_budget_exhausted")
                    raise ValueError(f"{kind}_budget_exhausted")

            cur = db.execute(
                "INSERT INTO calls(run,task,block,idempotency_key,cost,tokens,state,fault_type,status,ts,deadline,settled_ts) "
                "VALUES(?,?,?,?,?,?,?,?,?,?,?,NULL)",
                (run, task, block, idempotency_key, amount, tokens, "pending", "none", 0, now, deadline),
            )
            return int(cur.lastrowid)

    def settle(
        self,
        ticket: int,
        status: int,
        usage: dict | None,
        *,
        exc_name: str = "",
        sent_to_upstream: bool = True,
        headers_received: bool = False,
        retry_after_s: float | None = None,
        now: float | None = None,
    ) -> dict:
        now = time.time() if now is None else now
        usage = usage or {}
        with self.tx() as db:
            row = db.execute("SELECT run, cost, tokens, state FROM calls WHERE id=?", (ticket,)).fetchone()
            if not row or row[3] != "pending":
                raise ValueError("invalid_or_closed_reservation")
            run, reserved_cost, reserved_tokens, _ = row
            state, fault_type = classify_fault(
                status,
                usage,
                limits=self.limits,
                exc_name=exc_name,
                sent_to_upstream=sent_to_upstream,
                headers_received=headers_received,
            )
            if state == "settled":
                pt, ct = usage["prompt_tokens"], usage["completion_tokens"]
                cost_micro = math.ceil(pt * self.price_input + ct * self.price_output)
                tokens = pt + ct
            elif state in ("rate_limited", "transient_error", "conn_error_unbilled"):
                # Confirmed unbilled upstream refusal / 429 / 5xx before 200 generation.
                cost_micro = 0
                tokens = 0
            elif state == "blocked_fatal":
                # 401/402/403 from upstream: zero billed by provider, but triggers HARD global stop.
                cost_micro = 0
                tokens = 0
                db.execute(
                    "INSERT OR REPLACE INTO breaker_state(key,value,updated_ts) VALUES('fatal',?,?)",
                    (fault_type, now),
                )
            else:
                # `uncertain`: conservative billing retains full upper-bound reservation, isolated to this run!
                cost_micro = reserved_cost
                tokens = reserved_tokens

            db.execute(
                "UPDATE calls SET cost=?, tokens=?, state=?, fault_type=?, status=?, settled_ts=? WHERE id=?",
                (cost_micro, tokens, state, fault_type, status, now, ticket),
            )

            # Systemic transient fault cooldown (NOT permanent fatal kill!):
            # Only fires if `cooldown_threshold` transient faults occur across calls within `cooldown_window_s`,
            # or on explicit 429 Retry-After.
            cooldown_triggered = False
            if fault_type == "local_rate_limit":
                wait_s = min(60.0, max(2.0, float(retry_after_s or self.cooldown_duration_s)))
                db.execute(
                    "INSERT OR REPLACE INTO breaker_state(key,value,updated_ts) VALUES('cooldown_until',?,?)",
                    (str(now + wait_s), now),
                )
                cooldown_triggered = True
            elif fault_type in TRANSIENT_COOLDOWN_FAULTS:
                recent = db.execute(
                    "SELECT count(DISTINCT run), count(*) FROM calls "
                    "WHERE fault_type IN ('single_conn_error','transient_unavailable','local_rate_limit') AND ts>=?",
                    (now - self.cooldown_window_s,),
                ).fetchone()
                if recent[1] >= self.cooldown_threshold:
                    db.execute(
                        "INSERT OR REPLACE INTO breaker_state(key,value,updated_ts) VALUES('cooldown_until',?,?)",
                        (str(now + self.cooldown_duration_s), now),
                    )
                    cooldown_triggered = True

            return {
                "ticket": ticket,
                "run": run,
                "cost_micro": cost_micro,
                "cost_cny": cost_micro / 1_000_000.0,
                "tokens": tokens,
                "state": state,
                "fault_type": fault_type,
                "status": status,
                "fatal_breaker": fault_type in FATAL_GLOBAL_FAULTS,
                "cooldown_triggered": cooldown_triggered,
            }

    def summary(self) -> dict:
        with self.tx() as db:
            by_state = {
                r[0]: {"count": r[1], "cost_cny": round(r[2] / 1e6, 6), "tokens": r[3]}
                for r in db.execute("SELECT state, count(*), coalesce(sum(cost),0), coalesce(sum(tokens),0) FROM calls GROUP BY state").fetchall()
            }
            by_fault = {
                r[0]: {"count": r[1], "cost_cny": round(r[2] / 1e6, 6)}
                for r in db.execute("SELECT fault_type, count(*), coalesce(sum(cost),0) FROM calls GROUP BY fault_type").fetchall()
            }
            tot = db.execute("SELECT count(*), coalesce(sum(cost),0), coalesce(sum(tokens),0) FROM calls").fetchone()
            fatal = db.execute("SELECT value FROM breaker_state WHERE key='fatal'").fetchone()
            cd = db.execute("SELECT value FROM breaker_state WHERE key='cooldown_until'").fetchone()
        return {
            "total_rows": tot[0],
            "total_cost_cny": round(tot[1] / 1e6, 6),
            "total_tokens": tot[2],
            "stage_cap_cny": round(self.stage_cap_micro / 1e6, 6),
            "remaining_cny": round((self.stage_cap_micro - tot[1]) / 1e6, 6),
            "fatal_breaker": fatal[0] if fatal else None,
            "cooldown_until": float(cd[0]) if cd else 0.0,
            "by_state": by_state,
            "by_fault": by_fault,
        }


def classify_run_outcome(rows: list[dict], *, delivered: bool, rc: int, timed_out: bool, errors: list[str]) -> dict:
    """Explicitly separate Agent failure vs Infrastructure failure vs Limit vs Recovery eligibility (T02 §6.3)."""
    faults = [r.get("fault_type", "none") for r in rows if r.get("fault_type", "none") != "none"]
    fatal_faults = [f for f in faults if f in FATAL_GLOBAL_FAULTS]
    infra_faults = [f for f in faults if f != "none"]
    has_uncertain = any(r.get("book_state") == "uncertain" for r in rows)
    hit_limit = any(
        ("run_budget_exhausted" in str(e) or "budget_exhausted" in str(e) or "cap reached" in str(e))
        for e in errors
    ) or any(r.get("refused_reason", "").startswith("run_budget") for r in rows)

    if fatal_faults:
        category = "infra_fatal"
        recoverable = False
    elif timed_out and not delivered:
        category = "agent_timeout"
        recoverable = False
    elif infra_faults and not delivered:
        category = "infra_transient"
        # Recoverable only if the run never produced a valid submission and the failure was transient infra,
        # NOT a fatal account/budget stop. Block-level policy decides whether to rerun the whole block or slot.
        recoverable = True
    elif hit_limit:
        category = "agent_limit"
        recoverable = False
    elif rc != 0 and not delivered:
        category = "agent_error"
        recoverable = False
    else:
        category = "completed"
        recoverable = False

    return {
        "category": category,
        "is_infra_failure": category in ("infra_fatal", "infra_transient"),
        "is_agent_failure": category in ("agent_timeout", "agent_limit", "agent_error") or (category == "completed" and not delivered),
        "recoverable": recoverable,
        "has_uncertain_charge": has_uncertain,
        "faults": faults,
    }


def block_recovery_decision(block_runs: list[dict]) -> dict:
    """Decide whether a randomized paired/factorial block is complete, slot-recoverable, or must rerun whole block.

    Maintains randomization and pairing integrity:
    - Fatal global fault -> abort experiment cleanly.
    - Complete block (0 infra failures) -> include in primary & sensitivity analyses.
    - Partial transient infra failure in a paired block -> preserve original failed runs in full denominator,
      and schedule a fresh paired replacement block (never drop only the failed arm to avoid bias).
    """
    cats = [r.get("outcome_class", {}).get("category", "unknown") for r in block_runs]
    if any(c == "infra_fatal" for c in cats):
        return {"action": "abort_fatal", "complete": False, "infra_affected": sum(c.startswith("infra") for c in cats)}
    infra_n = sum(c == "infra_transient" for c in cats)
    if infra_n == 0:
        return {"action": "keep_complete", "complete": True, "infra_affected": 0}
    if infra_n == len(block_runs):
        return {"action": "rerun_whole_block", "complete": False, "infra_affected": infra_n}
    return {
        "action": "preserve_and_add_paired_replacement_block",
        "complete": False,
        "infra_affected": infra_n,
        "note": "Keep partial block in full-denominator report; report outage sensitivity separately without dropping single arms.",
    }
