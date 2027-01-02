"""P04-c Request-Level Accurate Budget Reservation & SQLite Accounting Book (Track B / T04).

Fixes P04-b's GLM-5.3 over-reservation (9.392128 CNY/call caused by reserving the full 1M context
window regardless of actual request size):
- Estimates a conservative input-token upper bound from the EXACT serialized JSON request
  (messages + tools + tool_choice + response_format + structural overhead) via tiktoken cl100k_base
  * 1.40 + 640 + 32*n_messages (or strict UTF-8 byte bound when tiktoken is unavailable).
- Enforces an explicit per-role/per-model Gateway context cap (`effective_context_cap`) BEFORE dispatch.
- Reserves `input_upper * price_in + (visible_output_cap + reasoning_upper_cap) * price_out`.
- Strictly preserves atomic SQLite `BEGIN IMMEDIATE`, concurrent reservation, idempotency dedup,
  conservative `uncertain` billing (retaining per-request bound on timeout/missing usage),
  restart recovery, and fatal global breaker on 401/402/403/global budget exhaustion.
- Never releases prior P04-b uncertain charges without verified provider billing records.
"""
from __future__ import annotations

import json
import math
import sqlite3
import time
from contextlib import closing, contextmanager
from pathlib import Path

from quantevo.p04.gateway_book import FATAL_GLOBAL_FAULTS, TRANSIENT_COOLDOWN_FAULTS, classify_fault

try:
    import tiktoken  # type: ignore

    _ENC = tiktoken.get_encoding("cl100k_base")
except Exception:
    _ENC = None


def estimate_input_tokens_upper(req: dict, *, effective_context_cap: int) -> tuple[int, dict]:
    """Compute a verified conservative input-token upper bound from the exact serialized request.

    Includes system/user/assistant/tool messages, tool schemas, tool_choice, and response_format.
    Raises ValueError('context_cap_exceeded') if the bound exceeds `effective_context_cap`.
    """
    counted_obj = {
        "messages": req.get("messages") or [],
        "tools": req.get("tools") or [],
        "tool_choice": req.get("tool_choice"),
        "response_format": req.get("response_format"),
    }
    serialized = json.dumps(counted_obj, ensure_ascii=False, separators=(",", ":"))
    raw_bytes = serialized.encode("utf-8")
    n_msgs = len(counted_obj["messages"])
    n_tools = len(counted_obj["tools"])
    overhead = 640 + 32 * n_msgs + 48 * n_tools

    if _ENC is not None:
        base_toks = len(_ENC.encode(serialized, disallowed_special=()))
        # 1.40x safety multiplier covers tokenizer differences between cl100k_base and GLM/DeepSeek tokenizers
        upper = math.ceil(base_toks * 1.40) + overhead
        method = "tiktoken_cl100k_x1.40"
    else:
        # Strict byte-based fallback (1 token >= ~1.4 UTF-8 bytes even for dense CJK/JSON)
        base_toks = math.ceil(len(raw_bytes) / 1.4)
        upper = base_toks + overhead
        method = "utf8_bytes_div_1.4"

    if upper > int(effective_context_cap):
        raise ValueError(f"context_cap_exceeded:{upper}>{effective_context_cap}")

    return int(upper), {
        "method": method,
        "serialized_bytes": len(raw_bytes),
        "base_tokens": int(base_toks),
        "upper_tokens": int(upper),
        "n_messages": n_msgs,
        "n_tools": n_tools,
        "effective_context_cap": int(effective_context_cap),
    }


def compute_request_reservation(
    req: dict,
    *,
    effective_context_cap: int,
    visible_output_cap: int,
    reasoning_upper_cap: int,
    price_input: float,
    price_output: float,
) -> tuple[int, int, dict]:
    """Return `(cost_micro_cny, total_tokens_upper, breakdown)` for ONE specific request."""
    in_upper, in_info = estimate_input_tokens_upper(req, effective_context_cap=effective_context_cap)
    req_max = int(req.get("max_tokens") or visible_output_cap)
    vis_cap = min(max(1, req_max), int(visible_output_cap))
    out_upper = vis_cap + max(0, int(reasoning_upper_cap))
    total_tokens = in_upper + out_upper
    cost_micro = math.ceil(in_upper * float(price_input) + out_upper * float(price_output))
    return int(cost_micro), int(total_tokens), {
        **in_info,
        "visible_output_cap": vis_cap,
        "reasoning_upper_cap": max(0, int(reasoning_upper_cap)),
        "output_upper_tokens": out_upper,
        "total_tokens_upper": total_tokens,
        "cost_micro_cny": int(cost_micro),
        "cost_cny": round(cost_micro / 1_000_000.0, 6),
    }


class BookV3:
    """Authoritative SQLite reservation book for P04-c with per-request conservative bounds."""

    def __init__(
        self,
        path: Path | str,
        limits: dict,
        *,
        stage_cap_cny: float,
        price_input: float,
        price_output: float,
        cooldown_threshold: int = 3,
        cooldown_window_s: float = 120.0,
        cooldown_duration_s: float = 10.0,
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
                    model TEXT NOT NULL,
                    idempotency_key TEXT UNIQUE,
                    cost INTEGER NOT NULL,
                    tokens INTEGER NOT NULL,
                    reserved_input_upper INTEGER NOT NULL,
                    reserved_output_upper INTEGER NOT NULL,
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

    def recover_after_restart(self, now: float | None = None) -> dict:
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

    def reserve_for_request(
        self,
        *,
        run: str,
        task: str,
        block: str,
        model: str,
        deadline: float,
        req: dict,
        idempotency_key: str | None = None,
        now: float | None = None,
    ) -> tuple[int, dict]:
        now = time.time() if now is None else now
        eff_ctx = int(self.limits["effective_context_cap"])
        vis_out = int(self.limits["visible_output_cap"])
        reas_out = int(self.limits["reasoning_upper_cap"])
        amount, tokens, breakdown = compute_request_reservation(
            req,
            effective_context_cap=eff_ctx,
            visible_output_cap=vis_out,
            reasoning_upper_cap=reas_out,
            price_input=self.price_input,
            price_output=self.price_output,
        )
        with self.tx() as db:
            db.execute(
                "UPDATE calls SET state='uncertain', fault_type='request_timeout', settled_ts=? "
                "WHERE state='pending' AND deadline<?",
                (now, now),
            )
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
                "INSERT INTO calls(run,task,block,model,idempotency_key,cost,tokens,reserved_input_upper,reserved_output_upper,state,fault_type,status,ts,deadline,settled_ts) "
                "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,NULL)",
                (
                    run,
                    task,
                    block,
                    model,
                    idempotency_key,
                    amount,
                    tokens,
                    breakdown["upper_tokens"],
                    breakdown["output_upper_tokens"],
                    "pending",
                    "none",
                    0,
                    now,
                    deadline,
                ),
            )
            return int(cur.lastrowid), breakdown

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
            row = db.execute(
                "SELECT run, cost, tokens, reserved_input_upper, reserved_output_upper, state FROM calls WHERE id=?",
                (ticket,),
            ).fetchone()
            if not row or row[5] != "pending":
                raise ValueError("invalid_or_closed_reservation")
            run, reserved_cost, reserved_tokens, res_in, res_out, _ = row
            check_limits = {"context": max(res_in, int(self.limits["effective_context_cap"])), "output": max(res_out, int(self.limits["visible_output_cap"]) + int(self.limits["reasoning_upper_cap"]))}
            state, fault_type = classify_fault(
                status,
                usage,
                limits=check_limits,
                exc_name=exc_name,
                sent_to_upstream=sent_to_upstream,
                headers_received=headers_received,
            )
            bound_violated = False
            if state == "settled":
                pt, ct = usage["prompt_tokens"], usage["completion_tokens"]
                cost_micro = math.ceil(pt * self.price_input + ct * self.price_output)
                tokens = pt + ct
                if pt > res_in or ct > res_out or cost_micro > reserved_cost:
                    bound_violated = True
            elif state in ("rate_limited", "transient_error", "conn_error_unbilled"):
                cost_micro = 0
                tokens = 0
            elif state == "blocked_fatal":
                cost_micro = 0
                tokens = 0
                db.execute(
                    "INSERT OR REPLACE INTO breaker_state(key,value,updated_ts) VALUES('fatal',?,?)",
                    (fault_type, now),
                )
            else:
                cost_micro = reserved_cost
                tokens = reserved_tokens

            db.execute(
                "UPDATE calls SET cost=?, tokens=?, state=?, fault_type=?, status=?, settled_ts=? WHERE id=?",
                (cost_micro, tokens, state, fault_type, status, now, ticket),
            )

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
                    "SELECT count(*) FROM calls "
                    "WHERE fault_type IN ('single_conn_error','transient_unavailable','local_rate_limit') AND ts>=?",
                    (now - self.cooldown_window_s,),
                ).fetchone()
                if recent[0] >= self.cooldown_threshold:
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
                "reservation_bound_violated": bound_violated,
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
            by_model = {
                r[0]: {"count": r[1], "cost_cny": round(r[2] / 1e6, 6), "tokens": r[3]}
                for r in db.execute("SELECT model, count(*), coalesce(sum(cost),0), coalesce(sum(tokens),0) FROM calls GROUP BY model").fetchall()
            }
            tot = db.execute("SELECT count(*), coalesce(sum(cost),0), coalesce(sum(tokens),0) FROM calls").fetchone()
            fatal = db.execute("SELECT value FROM breaker_state WHERE key='fatal'").fetchone()
        return {
            "total_rows": tot[0],
            "total_cost_cny": round(tot[1] / 1e6, 6),
            "total_tokens": tot[2],
            "stage_cap_cny": round(self.stage_cap_micro / 1e6, 6),
            "remaining_cny": round((self.stage_cap_micro - tot[1]) / 1e6, 6),
            "fatal_breaker": fatal[0] if fatal else None,
            "by_state": by_state,
            "by_fault": by_fault,
            "by_model": by_model,
        }
