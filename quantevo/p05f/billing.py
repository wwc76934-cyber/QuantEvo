"""P05-F Verifiable Billing Gate, Atomic Micro-CNY Ledger & Preflight Check (Section 3.3).

Hard rules enforced:
1. Never uses historical average cost as a hard budget.
2. Never assumes `max_tokens` covers reasoning tokens; per-call upper bound covers:
   `input_upper_tokens * input_price + (max_tokens + conservative_reasoning_upper_tokens) * output_price`
   rounded UP to integer micro-CNY (1 CNY = 1_000_000 micro-CNY).
3. Enforces global, per-run, and recovery-chain caps atomically via SQLite `BEGIN IMMEDIATE`.
4. Serial request allocation; retries create new attempt tickets; interrupted / timeout / missing-usage
   calls remain conservatively billed at full reserved upper bound until verifiable usage arrives.
5. Any actual cost exceeding its reservation is billed at actual cost AND trips a permanent breaker.
6. Live cloud calls are FAIL-CLOSED until ALL THREE explicit unlocks exist:
   (a) Explicit paid authorization > 0 (<= 10.0 CNY pilot design unless raised by owner),
   (b) Verified provider spending cap OR confirmed deterministic output+reasoning upper bound,
   (c) Explicit owner confirmation of permitted derived-statistics egress scope (or synthetic panel).
"""
from __future__ import annotations

from contextlib import closing
from dataclasses import dataclass
from datetime import datetime, timezone
import json
import math
from pathlib import Path
import sqlite3
from typing import Any
import urllib.error
import urllib.request

from quantevo.secrets import load_llm_secret

from . import LAB, OUT, ROOT, fingerprint, load_cfg, read, save, validate_model_policy


def _utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


@dataclass(frozen=True)
class UnlockPolicy:
    """Explicit owner unlocks required before ANY live paid cloud request may be sent."""
    authorized_paid_cny: float = 0.0
    provider_cap_confirmed: bool = False
    egress_scope_confirmed: bool = False
    egress_scope: str = "none"  # "signed_aggregate_only" | "synthetic_only" | "none"


def compute_upper_bound_micro(
    *,
    model_id: str,
    payload: dict[str, Any],
    cfg: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Deterministic conservative upper bound in micro-CNY covering input + visible output + reasoning."""
    c = cfg or load_cfg()
    validate_model_policy(model_id, cfg=c)
    pricing = (c.get("billing", {}).get("model_pricing_cny_per_mtok") or {}).get(model_id)
    if not pricing:
        raise ValueError(f"No verified pricing/upper-bound contract for model: {model_id}")

    # Conservative UTF-8 byte count + framing overhead (UTF-8 bytes >= token count for ASCII/mixed JSON;
    # 1.25x safety margin + 2048 framing tokens ensures input bound is strictly conservative).
    raw_bytes = len(json.dumps(payload, ensure_ascii=False).encode("utf-8"))
    input_upper = math.ceil(raw_bytes * 1.25) + 2048
    max_ctx = int(pricing["max_context_tokens"])
    if input_upper > max_ctx:
        raise ValueError(f"Request input upper bound ({input_upper}) exceeds model context cap ({max_ctx})")

    req_max_tokens = int(payload.get("max_tokens") or pricing["max_visible_output_tokens"])
    if req_max_tokens > int(pricing["max_visible_output_tokens"]):
        raise ValueError(f"Requested max_tokens ({req_max_tokens}) exceeds allowed cap ({pricing['max_visible_output_tokens']})")

    # Never assume max_tokens covers reasoning! Always reserve conservative_reasoning_upper_tokens
    # unless explicitly overridden by a higher conservative ceiling.
    reasoning_upper = int(pricing["conservative_reasoning_upper_tokens"])
    output_upper = req_max_tokens + reasoning_upper

    in_rate = float(pricing["input"])
    out_rate = float(pricing["output"])
    # 1 CNY/Mtok = 1 micro-CNY per token
    upper_micro = math.ceil(input_upper * in_rate + output_upper * out_rate)
    return {
        "model": model_id,
        "input_upper_tokens": input_upper,
        "visible_output_cap": req_max_tokens,
        "reasoning_upper_tokens": reasoning_upper,
        "output_upper_tokens": output_upper,
        "input_cny_per_mtok": in_rate,
        "output_cny_per_mtok": out_rate,
        "upper_bound_micro": upper_micro,
        "upper_bound_cny": round(upper_micro / 1_000_000.0, 6),
    }


def query_siliconflow_catalog_free(cfg: dict[str, Any] | None = None) -> dict[str, Any]:
    """Perform a zero-billing GET /v1/models check to verify live model availability."""
    c = cfg or load_cfg()
    primary = c["billing"]["primary_model"]
    base_url = c["billing"]["provider_base_url"].rstrip("/")
    try:
        sec = load_llm_secret()
    except Exception as exc:
        return {"reachable": False, "error": f"secret_unavailable: {exc}", "primary_model_live": False}
    req = urllib.request.Request(
        f"{base_url}/models",
        headers={"Authorization": "Bearer " + sec["LLM_API_KEY"]},
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        ids = sorted(m["id"] for m in data.get("data", []))
        return {
            "reachable": True,
            "total_models": len(ids),
            "primary_model": primary,
            "primary_model_live": primary in ids,
            "v4_family_live": [x for x in ids if "DeepSeek-V4" in x],
            "userinfo_deprecated": True,
            "checked_utc": _utc(),
        }
    except Exception as exc:
        return {"reachable": False, "error": str(exc), "primary_model_live": False}


def preflight_check(
    *,
    policy: UnlockPolicy | None = None,
    check_catalog: bool = False,
    cfg: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Evaluate all pre-flight readiness gates and return exact blockers & minimal unblock steps."""
    c = cfg or load_cfg()
    pol = policy or UnlockPolicy()
    p05d_dec_path = ROOT / "experiments" / "p05d" / "decision.json"
    p05d_dec = read(p05d_dec_path) if p05d_dec_path.is_file() else {}

    primary = c["billing"]["primary_model"]
    validate_model_policy(primary, cfg=c)

    catalog = query_siliconflow_catalog_free(c) if check_catalog else {
        "reachable": None,
        "primary_model": primary,
        "note": "Pass --check-catalog to perform free GET /v1/models check.",
    }

    blockers: list[dict[str, str]] = []
    if pol.authorized_paid_cny <= 0.0:
        blockers.append({
            "code": "NO_NEW_PAID_AUTHORIZATION",
            "detail": (
                f"P05-F Section 3.3 marks the {c['billing']['pilot_design_budget_cny']:.2f} CNY pilot scale as "
                "design-only, NOT active paid authorization. P05-D billing_closed="
                f"{p05d_dec.get('billing_closed')} remains respected."
            ),
            "minimal_unblock": "Owner grants explicit 10.00 CNY paid authorization via --authorize-paid-cny 10.0",
        })
    if not pol.provider_cap_confirmed:
        blockers.append({
            "code": "PROVIDER_CAP_OR_REASONING_BOUND_UNCONFIRMED",
            "detail": (
                "SiliconFlow /user/info is deprecated and max_tokens excludes reasoning_tokens (9/32 GLM overshoots in P05-D). "
                "DeepSeek-V4.1-Flash had 0/117 reasoning tokens and 0 overshoots in P05-D with enable_thinking=false, "
                "but provider-side monthly spend cap or dedicated capped API key must be confirmed by owner."
            ),
            "minimal_unblock": (
                "Set a 10 CNY monthly spend limit (or dedicated capped key) in SiliconFlow console and pass "
                "--provider-cap-confirmed (coupled with enable_thinking=false + local 8192-token reasoning upper bound)."
            ),
        })
    if not pol.egress_scope_confirmed or pol.egress_scope not in ("signed_aggregate_only", "synthetic_only"):
        blockers.append({
            "code": "DATA_EGRESS_SCOPE_UNCONFIRMED",
            "detail": (
                "Real CSI500 derived aggregate statistics (RankIC, OLS residuals, TS-CSNet backtest metrics) "
                "require explicit owner confirmation before transmitting to SiliconFlow cloud API."
            ),
            "minimal_unblock": (
                "Confirm --egress-scope signed_aggregate_only --egress-scope-confirmed for real CSI500 aggregate stats "
                "(raw OHLCV & stock IDs remain hard-blocked by Egress V3.1), or use --egress-scope synthetic_only."
            ),
        })

    # Sample deterministic upper bound for a typical 16KB request on DeepSeek-V4.1-Flash
    sample_bound = compute_upper_bound_micro(
        model_id=primary,
        payload={"model": primary, "messages": [{"role": "user", "content": "x" * 16000}], "max_tokens": 2048},
        cfg=c,
    )
    return {
        "stage": "P05-F",
        "primary_model": primary,
        "provider": c["billing"]["provider"],
        "p05d_billing_closed_preserved": bool(p05d_dec.get("billing_closed")),
        "previous_p05b_p05d_conservative_cny": c["billing"]["previous_p05b_p05d_conservative_cny"],
        "pilot_design_budget_cny": c["billing"]["pilot_design_budget_cny"],
        "per_run_cap_cny": c["billing"]["per_run_cap_cny"],
        "authorized_paid_cny": pol.authorized_paid_cny,
        "catalog_check": catalog,
        "sample_16kb_request_upper_bound": sample_bound,
        "ready_for_paid_cloud_run": len(blockers) == 0,
        "blockers": blockers,
        "checked_utc": _utc(),
    }


class BillingLedgerF:
    """Atomic SQLite micro-CNY ledger enforcing global, per-run, and recovery-chain hard caps."""

    def __init__(
        self,
        db_path: Path | None = None,
        *,
        global_cap_cny: float = 10.0,
        per_run_cap_cny: float = 1.5,
        cfg: dict[str, Any] | None = None,
    ):
        self.cfg = cfg or load_cfg()
        self.db_path = Path(db_path) if db_path else (LAB / "ledger" / "p05f_ledger.sqlite3")
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.global_cap_micro = int(round(global_cap_cny * 1_000_000))
        self.per_run_cap_micro = int(round(per_run_cap_cny * 1_000_000))
        self._init_db()

    def _init_db(self) -> None:
        with closing(sqlite3.connect(self.db_path, timeout=15)) as db, db:
            db.execute(
                """CREATE TABLE IF NOT EXISTS tickets (
                    run_id TEXT NOT NULL,
                    chain_id TEXT NOT NULL,
                    attempt_index INTEGER NOT NULL,
                    model TEXT NOT NULL,
                    request_fp TEXT NOT NULL,
                    reserved_micro INTEGER NOT NULL,
                    charged_micro INTEGER NOT NULL,
                    state TEXT NOT NULL,
                    prompt_tokens INTEGER,
                    completion_tokens INTEGER,
                    reasoning_tokens INTEGER,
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

    def reserve(
        self,
        *,
        run_id: str,
        chain_id: str,
        attempt_index: int,
        model_id: str,
        payload: dict[str, Any],
        is_free_local_endpoint: bool = False,
    ) -> dict[str, Any]:
        """Atomically reserve conservative upper bound before dispatching a request."""
        if is_free_local_endpoint:
            bound = {"upper_bound_micro": 0, "upper_bound_cny": 0.0, "model": model_id}
            reserved_micro = 0
        else:
            bound = compute_upper_bound_micro(model_id=model_id, payload=payload, cfg=self.cfg)
            reserved_micro = int(bound["upper_bound_micro"])

        req_fp = fingerprint(payload)
        with closing(sqlite3.connect(self.db_path, timeout=15)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            tripped, reason = db.execute("SELECT tripped, reason FROM breaker WHERE id=1").fetchone()
            if tripped:
                raise PermissionError(f"Billing circuit breaker tripped: {reason}")

            # Idempotency check: duplicate (run_id, attempt_index) must never double-reserve
            existing = db.execute(
                "SELECT request_fp, state, reserved_micro FROM tickets WHERE run_id=? AND attempt_index=?",
                (run_id, attempt_index),
            ).fetchone()
            if existing is not None:
                raise ValueError(f"Duplicate attempt ticket ({run_id}, attempt={attempt_index}, state={existing[1]})")

            # Enforce global, run, and recovery-chain caps conservatively (settled + reserved + uncertain + bound)
            global_used = int(db.execute("SELECT COALESCE(SUM(charged_micro), 0) FROM tickets").fetchone()[0])
            chain_used = int(
                db.execute("SELECT COALESCE(SUM(charged_micro), 0) FROM tickets WHERE chain_id=?", (chain_id,)).fetchone()[0]
            )
            if not is_free_local_endpoint:
                if global_used + reserved_micro > self.global_cap_micro:
                    raise PermissionError(
                        f"Global cap exceeded: used={global_used} + reserve={reserved_micro} > cap={self.global_cap_micro}"
                    )
                if chain_used + reserved_micro > self.per_run_cap_micro:
                    raise PermissionError(
                        f"Run/chain cap exceeded: chain_used={chain_used} + reserve={reserved_micro} > cap={self.per_run_cap_micro}"
                    )

            db.execute(
                """INSERT INTO tickets(
                    run_id, chain_id, attempt_index, model, request_fp, reserved_micro, charged_micro,
                    state, created_utc
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 'reserved', ?)""",
                (run_id, chain_id, attempt_index, model_id, req_fp, reserved_micro, reserved_micro, _utc()),
            )
        return {
            "run_id": run_id,
            "chain_id": chain_id,
            "attempt_index": attempt_index,
            "request_fp": req_fp,
            "reserved_micro": reserved_micro,
            "bound": bound,
        }

    def settle(
        self,
        *,
        run_id: str,
        attempt_index: int,
        model_id: str,
        usage: dict[str, Any] | None,
        status: str = "ok",
        is_free_local_endpoint: bool = False,
        note: str = "",
    ) -> dict[str, Any]:
        """Settle a reserved ticket. Missing usage/timeout stays conservatively billed at reserved_micro.
        Any actual charge exceeding reserved_micro bills actual cost AND trips permanent breaker!"""
        with closing(sqlite3.connect(self.db_path, timeout=15)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute(
                "SELECT reserved_micro, state FROM tickets WHERE run_id=? AND attempt_index=?",
                (run_id, attempt_index),
            ).fetchone()
            if row is None:
                raise KeyError(f"Unknown ticket ({run_id}, {attempt_index})")
            reserved_micro = int(row[0])

            pt = int((usage or {}).get("prompt_tokens") or 0)
            ct = int((usage or {}).get("completion_tokens") or 0)
            rt = int(((usage or {}).get("completion_tokens_details") or {}).get("reasoning_tokens") or 0)

            if is_free_local_endpoint:
                charged_micro = 0
                final_state = "settled_free_local" if status == "ok" else f"fault_{status}"
                tripped = False
            elif status != "ok" or (pt == 0 and ct == 0):
                # Conservative hold: interrupted, timed out, or missing usage keeps FULL reserved_micro!
                charged_micro = reserved_micro
                final_state = "uncertain" if status in ("timeout", "interrupted", "missing_usage", "ok") else f"fault_{status}"
                tripped = False
            else:
                pricing = (self.cfg.get("billing", {}).get("model_pricing_cny_per_mtok") or {})[model_id]
                actual_micro = math.ceil(pt * float(pricing["input"]) + ct * float(pricing["output"]))
                charged_micro = actual_micro
                if actual_micro > reserved_micro:
                    final_state = "bound_exceeded"
                    tripped = True
                    db.execute(
                        "UPDATE breaker SET tripped=1, reason=?, tripped_utc=? WHERE id=1",
                        (f"Overshoot on {run_id}#{attempt_index}: actual={actual_micro} > reserved={reserved_micro}", _utc()),
                    )
                else:
                    final_state = "settled"
                    tripped = False

            db.execute(
                """UPDATE tickets
                   SET charged_micro=?, state=?, prompt_tokens=?, completion_tokens=?, reasoning_tokens=?,
                       settled_utc=?, note=?
                   WHERE run_id=? AND attempt_index=?""",
                (charged_micro, final_state, pt, ct, rt, _utc(), note, run_id, attempt_index),
            )
        return {
            "run_id": run_id,
            "attempt_index": attempt_index,
            "reserved_micro": reserved_micro,
            "charged_micro": charged_micro,
            "state": final_state,
            "breaker_tripped": tripped,
        }

    def summary(self, *, chain_id: str | None = None) -> dict[str, Any]:
        with closing(sqlite3.connect(self.db_path, timeout=15)) as db:
            tripped, reason = db.execute("SELECT tripped, reason FROM breaker WHERE id=1").fetchone()
            if chain_id:
                rows = db.execute(
                    "SELECT state, COUNT(*), COALESCE(SUM(charged_micro), 0) FROM tickets WHERE chain_id=? GROUP BY state",
                    (chain_id,),
                ).fetchall()
            else:
                rows = db.execute(
                    "SELECT state, COUNT(*), COALESCE(SUM(charged_micro), 0) FROM tickets GROUP BY state"
                ).fetchall()
        by_state = {str(st): {"count": int(cnt), "micro_cny": int(mc), "cny": round(mc / 1_000_000.0, 6)} for st, cnt, mc in rows}
        total_micro = sum(v["micro_cny"] for v in by_state.values())
        cap = self.per_run_cap_micro if chain_id else self.global_cap_micro
        return {
            "chain_id": chain_id,
            "breaker_tripped": bool(tripped),
            "breaker_reason": reason,
            "by_state": by_state,
            "total_conservative_micro": total_micro,
            "total_conservative_cny": round(total_micro / 1_000_000.0, 6),
            "cap_micro": cap,
            "remaining_micro": max(0, cap - total_micro),
            "remaining_cny": round(max(0, cap - total_micro) / 1_000_000.0, 6),
        }
