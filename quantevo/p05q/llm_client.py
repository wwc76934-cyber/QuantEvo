"""P05-Q Isolated Atomic Billing Ledger, Egress Guard & Live DeepSeek-V4.1-Flash Client.

Strict guarantees:
1. Dedicated P05-Q SQLite ledger (`.lab/p05q/ledger/shared.sqlite3`); NEVER mutates P05-P ledger.
2. Enforces fresh explicit P05-Q authorization (`P05Q_AUTHORIZED` & `P05Q_PRIOR_CONFIRMED=19093098`).
3. Only permits `deepseek-ai/DeepSeek-V4.1-Flash`; fail-closed live `/v1/models` catalog verification.
4. Defaults `enable_thinking=False` (`reasoning_reserve=0`, `max_tokens=4096`); explicit thinking
   opt-in enforces upgraded `32,768`-token conservative reserve (`> 1.98x` P05-P's 16,515 overshoot).
5. Pre-send outbound egress scanner blocks secrets, stock tickers, and raw price dumps.
6. Never persists private reasoning/chain-of-thought text (`reasoning_content` discarded in memory).
"""
from __future__ import annotations

from contextlib import closing
from datetime import datetime, timezone
import json
import math
from pathlib import Path
import re
import sqlite3
import time
from typing import Any
import urllib.error
import urllib.request

from quantevo.p05g.billing import verify_model_available_in_catalog
from quantevo.secrets import load_llm_secret

from . import DB, PRIMARY_MODEL, canonical_hash
from .billing_q import (
    INPUT_MICRO_PER_TOK,
    NON_THINKING_MAX_TOKENS,
    OUTPUT_MICRO_PER_TOK,
    check_p05q_authorization,
    compute_q_reserve_micro,
)


_FORBIDDEN_EGRESS_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("secret_key", re.compile(r"sk-[A-Za-z0-9]{12,}")),
    ("bearer_token", re.compile(r"Bearer\s+[A-Za-z0-9_\-\.]{16,}")),
    ("cn_ticker_suffix", re.compile(r"\b(?:00|30|60|68)\d{4}\.(?:SZ|SH|BJ)\b", re.I)),
    ("cn_ticker_prefix", re.compile(r"\b(?:sz|sh|bj)(?:00|30|60|68)\d{4}\b", re.I)),
]


def _utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def scan_outbound_egress(payload: dict[str, Any]) -> None:
    """Fail-closed outbound scan preventing secrets or individual stock tickers leaving host."""
    raw = json.dumps(payload, ensure_ascii=False)
    for label, pat in _FORBIDDEN_EGRESS_PATTERNS:
        m = pat.search(raw)
        if m:
            raise PermissionError(f"Outbound egress blocked ({label}): sensitive pattern detected.")
    if len(raw.encode("utf-8")) > 160_000:
        raise PermissionError(f"Outbound egress blocked: payload too large ({len(raw)} chars > 160KB cap).")


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise urllib.error.HTTPError(req.full_url, code, f"Redirect forbidden: {newurl}", headers, fp)


class SharedBillingLedgerQ:
    """Isolated atomic P05-Q micro-CNY ledger with upgraded thinking reserve & permanent breaker."""

    def __init__(
        self,
        db_path: Path | None = None,
        *,
        global_cap_cny: float | None = None,
        per_chain_cap_cny: float = 2.0,
    ):
        auth = check_p05q_authorization()
        if not auth["authorized"]:
            raise PermissionError("P05-Q paid authorization check failed: " + " | ".join(auth["blockers"]))
        authorized_cny = float(auth["authorized_cny"])
        cap_cny = authorized_cny if global_cap_cny is None else min(float(global_cap_cny), authorized_cny)
        if cap_cny <= 0.0 or cap_cny > 8.0:
            raise PermissionError(f"P05-Q cap {cap_cny} CNY outside approved (0, 8.0] ceiling.")

        self.db_path = Path(db_path) if db_path else DB
        # Hard guard: NEVER allow writing into P05-P or earlier ledgers
        if "p05p" in str(self.db_path).lower():
            raise PermissionError("Refusing to open historical P05-P ledger for write.")
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.global_cap_micro = int(round(cap_cny * 1_000_000))
        self.per_chain_cap_micro = int(round(per_chain_cap_cny * 1_000_000))
        self._init_db()

    def _init_db(self) -> None:
        with closing(sqlite3.connect(self.db_path, timeout=15)) as db, db:
            db.execute(
                """CREATE TABLE IF NOT EXISTS tickets (
                    run_id TEXT NOT NULL,
                    chain_id TEXT NOT NULL,
                    role TEXT NOT NULL,
                    attempt_index INTEGER NOT NULL,
                    model TEXT NOT NULL,
                    enable_thinking INTEGER NOT NULL DEFAULT 0,
                    request_fp TEXT NOT NULL,
                    reserved_micro INTEGER NOT NULL,
                    charged_micro INTEGER NOT NULL,
                    state TEXT NOT NULL,
                    prompt_tokens INTEGER,
                    completion_tokens INTEGER,
                    reasoning_tokens INTEGER,
                    observed_model TEXT,
                    created_utc TEXT NOT NULL,
                    settled_utc TEXT,
                    note TEXT,
                    PRIMARY KEY (run_id, attempt_index)
                )"""
            )
            db.execute(
                """CREATE TABLE IF NOT EXISTS breaker (
                    id INTEGER PRIMARY KEY CHECK (id = 1),
                    tripped INTEGER NOT NULL DEFAULT 0,
                    reason TEXT,
                    tripped_utc TEXT
                )"""
            )
            db.execute("INSERT OR IGNORE INTO breaker(id, tripped) VALUES(1, 0)")

    def next_attempt_index(self, run_id: str) -> int:
        with closing(sqlite3.connect(self.db_path, timeout=15)) as db:
            row = db.execute(
                "SELECT COALESCE(MAX(attempt_index), 0) FROM tickets WHERE run_id=?",
                (run_id,),
            ).fetchone()
        return int(row[0] or 0) + 1

    def reserve(
        self,
        *,
        run_id: str,
        chain_id: str,
        attempt_index: int,
        payload: dict[str, Any],
        role: str = "research",
        enable_thinking: bool = False,
        per_chain_cap_override_micro: int | None = None,
    ) -> dict[str, Any]:
        bound = compute_q_reserve_micro(payload=payload, enable_thinking=enable_thinking)
        reserved_micro = int(bound["reserved_micro"])
        req_fp = canonical_hash(payload)[:24]
        chain_cap = self.per_chain_cap_micro if per_chain_cap_override_micro is None else int(per_chain_cap_override_micro)

        with closing(sqlite3.connect(self.db_path, timeout=15)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            tripped, reason = db.execute("SELECT tripped, reason FROM breaker WHERE id=1").fetchone()
            if tripped:
                raise PermissionError(f"P05-Q circuit breaker tripped: {reason}")

            existing = db.execute(
                "SELECT state FROM tickets WHERE run_id=? AND attempt_index=?",
                (run_id, attempt_index),
            ).fetchone()
            if existing is not None:
                raise ValueError(f"Duplicate ticket ({run_id}, attempt={attempt_index}, state={existing[0]})")

            global_used = int(db.execute("SELECT COALESCE(SUM(charged_micro), 0) FROM tickets").fetchone()[0])
            chain_used = int(
                db.execute("SELECT COALESCE(SUM(charged_micro), 0) FROM tickets WHERE chain_id=?", (chain_id,)).fetchone()[0]
            )
            if global_used + reserved_micro > self.global_cap_micro:
                raise PermissionError(
                    f"P05-Q global cap exceeded: used={global_used} + reserve={reserved_micro} > cap={self.global_cap_micro}"
                )
            if chain_used + reserved_micro > chain_cap:
                raise PermissionError(
                    f"P05-Q chain cap exceeded ({chain_id}): used={chain_used} + reserve={reserved_micro} > cap={chain_cap}"
                )

            db.execute(
                """INSERT INTO tickets(
                    run_id, chain_id, role, attempt_index, model, enable_thinking, request_fp,
                    reserved_micro, charged_micro, state, created_utc
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'reserved', ?)""",
                (
                    run_id,
                    chain_id,
                    role,
                    attempt_index,
                    PRIMARY_MODEL,
                    1 if enable_thinking else 0,
                    req_fp,
                    reserved_micro,
                    reserved_micro,
                    _utc(),
                ),
            )
        return {
            "run_id": run_id,
            "chain_id": chain_id,
            "attempt_index": attempt_index,
            "reserved_micro": reserved_micro,
            "bound": bound,
        }

    def settle(
        self,
        *,
        run_id: str,
        attempt_index: int,
        usage: dict[str, Any] | None,
        observed_models: list[str] | None,
        status: str = "ok",
        note: str = "",
    ) -> dict[str, Any]:
        obs = sorted({str(x) for x in (observed_models or []) if x})
        obs_str = ",".join(obs)

        with closing(sqlite3.connect(self.db_path, timeout=15)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute(
                "SELECT reserved_micro, state FROM tickets WHERE run_id=? AND attempt_index=?",
                (run_id, attempt_index),
            ).fetchone()
            if row is None:
                raise KeyError(f"Unknown ticket ({run_id}, {attempt_index})")
            reserved_micro, cur_state = int(row[0]), str(row[1])
            if cur_state != "reserved":
                raise ValueError(f"Duplicate settlement refused ({run_id}, {attempt_index}): state={cur_state}")

            u = usage or {}
            pt = u.get("prompt_tokens")
            ct = u.get("completion_tokens")
            rt = (u.get("completion_tokens_details") or {}).get("reasoning_tokens")
            pt_i = int(pt) if isinstance(pt, (int, float)) and pt >= 0 else -1
            ct_i = int(ct) if isinstance(ct, (int, float)) and ct >= 0 else -1
            rt_i = int(rt) if isinstance(rt, (int, float)) and rt >= 0 else 0

            tripped = False
            trip_reason = ""

            if status == "timeout":
                charged_micro = reserved_micro
                final_state = "uncertain_timeout"
            elif status in ("interrupted", "stream_truncated", "transport_error"):
                charged_micro = reserved_micro
                final_state = "uncertain_interrupted"
            elif status.startswith("http_"):
                code = int(status.split("_", 1)[1]) if status.split("_", 1)[1].isdigit() else 500
                if code in (400, 401, 403, 404, 422, 429):
                    charged_micro = 0
                    final_state = f"rejected_{status}"
                else:
                    charged_micro = reserved_micro
                    final_state = f"uncertain_{status}"
            elif not obs:
                charged_micro = reserved_micro
                final_state = "uncertain_missing_identity"
            elif set(obs) != {PRIMARY_MODEL}:
                charged_micro = reserved_micro
                final_state = "identity_mismatch"
                tripped = True
                trip_reason = f"Observed model mismatch on {run_id}#{attempt_index}: {obs} != {PRIMARY_MODEL}"
            elif pt_i <= 0 or ct_i <= 0:
                charged_micro = reserved_micro
                final_state = "uncertain_partial_usage"
            else:
                # SiliconFlow bills completion_tokens (which includes reasoning_tokens) at OUTPUT rate
                # Guard: if provider ever splits reasoning_tokens outside completion_tokens, use max(ct_i, rt_i)
                billed_out = max(ct_i, rt_i)
                actual_micro = int(math.ceil(pt_i * INPUT_MICRO_PER_TOK + billed_out * OUTPUT_MICRO_PER_TOK))
                if actual_micro > reserved_micro:
                    charged_micro = actual_micro
                    final_state = "bound_exceeded"
                    tripped = True
                    trip_reason = f"Cost overshoot on {run_id}#{attempt_index}: actual={actual_micro} > reserved={reserved_micro}"
                else:
                    charged_micro = actual_micro
                    final_state = "settled"

            db.execute(
                """UPDATE tickets
                   SET charged_micro=?, state=?, prompt_tokens=?, completion_tokens=?, reasoning_tokens=?,
                       observed_model=?, settled_utc=?, note=?
                   WHERE run_id=? AND attempt_index=?""",
                (
                    charged_micro,
                    final_state,
                    pt_i if pt_i >= 0 else None,
                    ct_i if ct_i >= 0 else None,
                    rt_i,
                    obs_str,
                    _utc(),
                    trip_reason or note,
                    run_id,
                    attempt_index,
                ),
            )
            if tripped:
                db.execute(
                    "UPDATE breaker SET tripped=1, reason=?, tripped_utc=? WHERE id=1",
                    (trip_reason, _utc()),
                )

        return {
            "run_id": run_id,
            "attempt_index": attempt_index,
            "state": final_state,
            "reserved_micro": reserved_micro,
            "charged_micro": charged_micro,
            "charged_cny": round(charged_micro / 1e6, 6),
            "prompt_tokens": pt_i if pt_i >= 0 else None,
            "completion_tokens": ct_i if ct_i >= 0 else None,
            "reasoning_tokens": rt_i,
            "observed_models": obs,
            "breaker_tripped": tripped,
            "trip_reason": trip_reason,
        }

    def summary(self) -> dict[str, Any]:
        with closing(sqlite3.connect(self.db_path, timeout=15)) as db:
            db.row_factory = sqlite3.Row
            br = db.execute("SELECT tripped, reason, tripped_utc FROM breaker WHERE id=1").fetchone()
            tot = db.execute("SELECT COUNT(*), COALESCE(SUM(charged_micro), 0) FROM tickets").fetchone()
            nt = db.execute(
                "SELECT COUNT(*), COALESCE(SUM(charged_micro), 0), MAX(completion_tokens), SUM(CASE WHEN state='bound_exceeded' THEN 1 ELSE 0 END) "
                "FROM tickets WHERE enable_thinking=0"
            ).fetchone()
            th = db.execute(
                "SELECT COUNT(*), COALESCE(SUM(charged_micro), 0), MAX(reasoning_tokens), MAX(completion_tokens), SUM(CASE WHEN state='bound_exceeded' THEN 1 ELSE 0 END) "
                "FROM tickets WHERE enable_thinking=1"
            ).fetchone()
            by_state = {
                str(r[0]): int(r[1])
                for r in db.execute("SELECT state, COUNT(*) FROM tickets GROUP BY state").fetchall()
            }
            by_role = {
                str(r[0]): {"tickets": int(r[1]), "cost_cny": round(int(r[2] or 0) / 1e6, 6)}
                for r in db.execute("SELECT role, COUNT(*), SUM(charged_micro) FROM tickets GROUP BY role").fetchall()
            }
        total_micro = int(tot[1] or 0)
        return {
            "ledger_label": "p05q/ledger/shared.sqlite3",
            "global_cap_cny": round(self.global_cap_micro / 1e6, 6),
            "total_tickets": int(tot[0] or 0),
            "total_charged_micro": total_micro,
            "total_charged_cny": round(total_micro / 1e6, 6),
            "remaining_cny": round((self.global_cap_micro - total_micro) / 1e6, 6),
            "breaker_tripped": bool(br["tripped"]) if br else False,
            "breaker_reason": br["reason"] if br else None,
            "non_thinking": {
                "tickets": int(nt[0] or 0),
                "cost_cny": round(int(nt[1] or 0) / 1e6, 6),
                "max_completion_tokens": int(nt[2] or 0),
                "overshoots": int(nt[3] or 0),
            },
            "thinking": {
                "tickets": int(th[0] or 0),
                "cost_cny": round(int(th[1] or 0) / 1e6, 6),
                "max_reasoning_tokens": int(th[2] or 0),
                "max_completion_tokens": int(th[3] or 0),
                "overshoots": int(th[4] or 0),
            },
            "states": by_state,
            "by_role": by_role,
        }


def extract_json_object(text: str) -> dict[str, Any]:
    """Robustly parse a single JSON object from an LLM reply (supports ```json code fences)."""
    raw = (text or "").strip()
    if not raw:
        raise ValueError("Empty LLM content; expected JSON object.")
    # Strip markdown fences if present
    fence = re.search(r"```(?:json)?\s*(\{.*\})\s*```", raw, re.S | re.I)
    if fence:
        raw = fence.group(1).strip()
    else:
        first = raw.find("{")
        last = raw.rfind("}")
        if first != -1 and last != -1 and last > first:
            raw = raw[first : last + 1]
    obj = json.loads(raw)
    if not isinstance(obj, dict):
        raise ValueError("Expected top-level JSON object.")
    return obj


class DeepSeekQClient:
    """Live SiliconFlow streaming client for `deepseek-ai/DeepSeek-V4.1-Flash` bound to SharedBillingLedgerQ."""

    def __init__(
        self,
        *,
        ledger: SharedBillingLedgerQ,
        temperature: float = 0.4,
        max_tokens: int = NON_THINKING_MAX_TOKENS,
        timeout_s: float = 150.0,
    ):
        self.ledger = ledger
        self.temperature = float(temperature)
        self.max_tokens = min(int(max_tokens), NON_THINKING_MAX_TOKENS)
        self.timeout_s = float(timeout_s)
        self.catalog = verify_model_available_in_catalog(PRIMARY_MODEL)
        sec = load_llm_secret()
        self.base_url = sec["LLM_BASE_URL"].rstrip("/")
        if "siliconflow" not in self.base_url.lower():
            raise PermissionError(f"Unexpected provider base URL: {self.base_url}")
        self._api_key = sec["LLM_API_KEY"]

    def chat(
        self,
        *,
        run_id: str,
        chain_id: str,
        attempt_index: int,
        messages: list[dict[str, Any]],
        role: str = "research",
        enable_thinking: bool = False,
        max_tokens: int | None = None,
        temperature: float | None = None,
        per_chain_cap_override_micro: int | None = None,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "model": PRIMARY_MODEL,
            "messages": messages,
            "temperature": self.temperature if temperature is None else float(temperature),
            "max_tokens": min(int(max_tokens or self.max_tokens), self.max_tokens),
            "enable_thinking": bool(enable_thinking),
            "stream": True,
            "stream_options": {"include_usage": True},
        }
        if getattr(self, "json_mode", False):
            payload["response_format"] = {"type": "json_object"}
        scan_outbound_egress(payload)
        resv = self.ledger.reserve(
            run_id=run_id,
            chain_id=chain_id,
            attempt_index=attempt_index,
            payload=payload,
            role=role,
            enable_thinking=enable_thinking,
            per_chain_cap_override_micro=per_chain_cap_override_micro,
        )

        req = urllib.request.Request(
            f"{self.base_url}/chat/completions",
            data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            headers={"Authorization": f"Bearer {self._api_key}", "Content-Type": "application/json"},
        )
        t0 = time.monotonic()
        timeout = max(self.timeout_s, 240.0 if enable_thinking else self.timeout_s)
        content_parts: list[str] = []
        observed_models: set[str] = set()
        usage: dict[str, Any] = {}
        saw_done = False
        status = "ok"
        note = ""

        try:
            opener = urllib.request.build_opener(_NoRedirect)
            with opener.open(req, timeout=timeout) as resp:
                for raw_line in resp:
                    if time.monotonic() - t0 > timeout + 30.0:
                        status = "timeout"
                        note = "stream_wall_exceeded"
                        break
                    if not raw_line.startswith(b"data:"):
                        continue
                    data_str = raw_line[5:].strip().decode("utf-8", errors="replace")
                    if not data_str:
                        continue
                    if data_str == "[DONE]":
                        saw_done = True
                        continue
                    chunk = json.loads(data_str)
                    if chunk.get("model"):
                        observed_models.add(str(chunk["model"]))
                    if chunk.get("usage"):
                        usage = chunk["usage"]
                    for ch in chunk.get("choices", []):
                        delta = ch.get("delta") or {}
                        # Deliberately ignore delta["reasoning_content"] — NEVER persist private CoT!
                        if delta.get("content"):
                            content_parts.append(str(delta["content"]))
            if status == "ok" and not saw_done:
                status = "stream_truncated"
                note = "missing_sse_done"
        except urllib.error.HTTPError as exc:
            status = f"http_{exc.code}"
            try:
                note = exc.read(512).decode("utf-8", errors="replace")[:200]
            except Exception:
                note = str(exc)[:200]
        except TimeoutError:
            status = "timeout"
            note = "socket_timeout"
        except Exception as exc:
            status = "transport_error"
            note = str(exc)[:200]

        elapsed = round(time.monotonic() - t0, 2)
        settled = self.ledger.settle(
            run_id=run_id,
            attempt_index=attempt_index,
            usage=usage,
            observed_models=sorted(observed_models),
            status=status,
            note=note,
        )
        if settled["breaker_tripped"]:
            raise PermissionError(f"P05-Q breaker tripped: {settled['trip_reason']}")

        return {
            "status": status,
            "note": note,
            "content": "".join(content_parts),
            "elapsed_s": elapsed,
            "reserved_micro": resv["reserved_micro"],
            "settlement": settled,
        }
