"""P05-G Shared Atomic Billing Ledger, Strict Loopback Validator & Catalog Gate (Section 3.4 & 4.1).

Fixes ALL billing & endpoint vulnerabilities found in P05-F review:
1. Strict URL parsing + `ipaddress.ip_address` loopback verification (no prefix spoofing!).
2. ONE shared SQLite ledger & circuit breaker across `probe`, `research`, `pilot`, `resume`,
   `follow`, and `proposer` under the same budget authorization.
3. Prevents duplicate settlement; handles partial missing usage (`prompt_tokens==0` or
   `completion_tokens==0`), stream interruption, timeout, missing/mismatched model identity,
   and overshoot anomalies conservatively.
4. Enforces live catalog check (`GET /v1/models`) before cloud calls — catalog failure or
   unavailable model strictly blocks dispatch.
5. Explicitly labels local 8192-token reasoning reserve as a **client-side conservative estimate**
   (NOT a provider-guaranteed absolute billing ceiling).
"""
from __future__ import annotations

from contextlib import closing
from dataclasses import dataclass
from datetime import datetime, timezone
import ipaddress
import json
import math
from pathlib import Path
import sqlite3
from typing import Any
import urllib.error
import urllib.parse
import urllib.request

from quantevo.secrets import load_llm_secret

from . import EGRESS_SCOPES, LAB, ROOT, fingerprint, load_cfg, read, validate_model_policy


def _utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def is_strict_loopback_endpoint(url: str | None) -> bool:
    """Strictly verify URL parses cleanly to a true loopback host (`127.0.0.1`, `::1`, or exact `localhost`)."""
    if not url or not isinstance(url, str):
        return False
    parsed = urllib.parse.urlparse(url.strip())
    if parsed.scheme not in ("http", "https"):
        return False
    if parsed.username or parsed.password:
        return False
    host = (parsed.hostname or "").lower()
    if not host:
        return False
    if host == "localhost":
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


@dataclass(frozen=True)
class UnlockPolicyG:
    authorized_paid_cny: float = 0.0
    cost_control_confirmed: bool = False
    egress_scope_confirmed: bool = False
    egress_scope: str = "none"  # "signed_aggregate_only" | "synthetic_only" | "none"


def compute_client_conservative_reserve_micro(
    *,
    model_id: str,
    payload: dict[str, Any],
    cfg: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Compute a CLIENT-SIDE conservative reservation in micro-CNY (explicitly NOT a provider guarantee)."""
    c = cfg or load_cfg()
    validate_model_policy(model_id, cfg=c)
    pricing = (c.get("billing", {}).get("model_pricing_cny_per_mtok") or {}).get(model_id)
    if not pricing:
        raise ValueError(f"No verified pricing table for model: {model_id}")

    raw_bytes = len(json.dumps(payload, ensure_ascii=False).encode("utf-8"))
    input_est = math.ceil(raw_bytes * 1.25) + 2048
    max_ctx = int(pricing["max_context_tokens"])
    if input_est > max_ctx:
        raise ValueError(f"Estimated input tokens ({input_est}) exceeds context cap ({max_ctx})")

    req_max_tokens = int(payload.get("max_tokens") or pricing["max_visible_output_tokens"])
    if req_max_tokens > int(pricing["max_visible_output_tokens"]):
        raise ValueError(f"max_tokens ({req_max_tokens}) exceeds cap ({pricing['max_visible_output_tokens']})")

    reasoning_est = int(pricing["client_conservative_reasoning_estimate_tokens"])
    output_est = req_max_tokens + reasoning_est
    in_rate = float(pricing["input"])
    out_rate = float(pricing["output"])
    reserve_micro = math.ceil(input_est * in_rate + output_est * out_rate)
    return {
        "model": model_id,
        "bound_kind": "client_side_conservative_estimate_not_provider_guarantee",
        "input_est_tokens": input_est,
        "visible_output_cap": req_max_tokens,
        "client_reasoning_estimate_tokens": reasoning_est,
        "output_est_tokens": output_est,
        "input_cny_per_mtok": in_rate,
        "output_cny_per_mtok": out_rate,
        "reserved_micro": reserve_micro,
        "reserved_cny": round(reserve_micro / 1_000_000.0, 6),
    }


def query_siliconflow_catalog_free(cfg: dict[str, Any] | None = None) -> dict[str, Any]:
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


def verify_model_available_in_catalog(
    model_id: str,
    *,
    catalog_fn=None,
    cfg: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Fail-closed model catalog availability check (Section 3.4 #7)."""
    c = cfg or load_cfg()
    validate_model_policy(model_id, cfg=c)
    fn = catalog_fn or query_siliconflow_catalog_free
    cat = fn(c)
    if not cat.get("reachable"):
        raise PermissionError(f"Model catalog unreachable; cloud dispatch blocked: {cat.get('error')}")
    if model_id == c["billing"]["primary_model"]:
        if not cat.get("primary_model_live"):
            raise PermissionError(f"Primary model unavailable in provider catalog: {model_id}")
    elif model_id not in (cat.get("v4_family_live") or []):
        raise PermissionError(f"Requested model unavailable in provider catalog: {model_id}")
    return cat


def preflight_check_g(
    *,
    policy: UnlockPolicyG | None = None,
    check_catalog: bool = True,
    catalog_fn=None,
    cfg: dict[str, Any] | None = None,
) -> dict[str, Any]:
    c = cfg or load_cfg()
    pol = policy or UnlockPolicyG()
    primary = c["billing"]["primary_model"]
    validate_model_policy(primary, cfg=c)

    if check_catalog:
        cat = (catalog_fn or query_siliconflow_catalog_free)(c)
    else:
        cat = {"reachable": None, "primary_model": primary, "primary_model_live": None}

    blockers: list[dict[str, str]] = []
    if check_catalog and (not cat.get("reachable") or not cat.get("primary_model_live")):
        blockers.append({
            "code": "MODEL_CATALOG_UNAVAILABLE",
            "detail": f"Catalog check failed or {primary} not live: {cat.get('error')}",
        })
    if pol.authorized_paid_cny <= 0.0:
        blockers.append({
            "code": "NO_PAID_AUTHORIZATION",
            "detail": "Explicit owner authorization (10.00 CNY pilot budget) required.",
        })
    if not pol.cost_control_confirmed:
        blockers.append({
            "code": "COST_CONTROL_UNCONFIRMED",
            "detail": (
                "SiliconFlow personal accounts do not guarantee per-key CNY hard caps and /user/info is deprecated; "
                "owner must explicitly acknowledge client-side 10 CNY shared SQLite cap + enable_thinking=false + "
                "permanent overshoot circuit breaker (plus optional console monthly cap)."
            ),
        })
    if pol.egress_scope not in ("signed_aggregate_only", "synthetic_only") or not pol.egress_scope_confirmed:
        blockers.append({
            "code": "EGRESS_SCOPE_UNCONFIRMED",
            "detail": "Owner must confirm egress scope (`signed_aggregate_only` for CSI500 derived stats or `synthetic_only`).",
        })

    sample = compute_client_conservative_reserve_micro(
        model_id=primary,
        payload={"model": primary, "messages": [{"role": "user", "content": "x" * 16000}], "max_tokens": 2048},
        cfg=c,
    )
    return {
        "stage": "P05-G",
        "primary_model": primary,
        "provider": c["billing"]["provider"],
        "pilot_design_budget_cny": c["billing"]["pilot_design_budget_cny"],
        "per_run_cap_cny": c["billing"]["per_run_cap_cny"],
        "authorized_paid_cny": pol.authorized_paid_cny,
        "egress_scope": pol.egress_scope,
        "catalog_check": cat,
        "sample_16kb_client_conservative_reserve": sample,
        "ready_for_paid_cloud_run": len(blockers) == 0,
        "blockers": blockers,
        "checked_utc": _utc(),
    }


def default_shared_ledger_path() -> Path:
    """Single shared ledger path across probe, research, pilot, resume, follow-up, and proposer."""
    return LAB / "ledger" / "p05g_shared.sqlite3"


class SharedBillingLedgerG:
    """Single shared atomic SQLite micro-CNY ledger with permanent overshoot/identity breaker."""

    FINAL_STATES = frozenset({
        "settled",
        "settled_free_local",
        "uncertain_timeout",
        "uncertain_interrupted",
        "uncertain_partial_usage",
        "uncertain_missing_identity",
        "bound_exceeded",
        "identity_mismatch",
    })

    def __init__(
        self,
        db_path: Path | None = None,
        *,
        global_cap_cny: float = 10.0,
        per_run_cap_cny: float = 1.5,
        cfg: dict[str, Any] | None = None,
    ):
        self.cfg = cfg or load_cfg()
        self.db_path = Path(db_path) if db_path else default_shared_ledger_path()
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
                    role TEXT NOT NULL,
                    attempt_index INTEGER NOT NULL,
                    model TEXT NOT NULL,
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

    def reserve(
        self,
        *,
        run_id: str,
        chain_id: str,
        attempt_index: int,
        model_id: str,
        payload: dict[str, Any],
        role: str = "research",
        is_free_local: bool = False,
        per_chain_cap_override_micro: int | None = None,
    ) -> dict[str, Any]:
        if is_free_local:
            bound = {"reserved_micro": 0, "reserved_cny": 0.0, "bound_kind": "free_local"}
            reserved_micro = 0
        else:
            bound = compute_client_conservative_reserve_micro(model_id=model_id, payload=payload, cfg=self.cfg)
            reserved_micro = int(bound["reserved_micro"])

        req_fp = fingerprint(payload)
        chain_cap = self.per_run_cap_micro if per_chain_cap_override_micro is None else int(per_chain_cap_override_micro)

        with closing(sqlite3.connect(self.db_path, timeout=15)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            tripped, reason = db.execute("SELECT tripped, reason FROM breaker WHERE id=1").fetchone()
            if tripped:
                raise PermissionError(f"Shared billing circuit breaker tripped: {reason}")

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
            if not is_free_local:
                if global_used + reserved_micro > self.global_cap_micro:
                    raise PermissionError(
                        f"Shared global budget exceeded: used={global_used} + reserve={reserved_micro} > cap={self.global_cap_micro}"
                    )
                if chain_used + reserved_micro > chain_cap:
                    raise PermissionError(
                        f"Chain budget exceeded ({chain_id}): used={chain_used} + reserve={reserved_micro} > cap={chain_cap}"
                    )

            db.execute(
                """INSERT INTO tickets(
                    run_id, chain_id, role, attempt_index, model, request_fp, reserved_micro, charged_micro,
                    state, created_utc
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'reserved', ?)""",
                (run_id, chain_id, role, attempt_index, model_id, req_fp, reserved_micro, reserved_micro, _utc()),
            )
        return {
            "run_id": run_id,
            "chain_id": chain_id,
            "role": role,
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
        observed_models: list[str] | None = None,
        status: str = "ok",
        is_free_local: bool = False,
        note: str = "",
    ) -> dict[str, Any]:
        """Settle a reserved ticket ONCE. Duplicate settlement is strictly rejected.
        Missing/partial usage, interrupted streams, timeouts, or missing/mismatched model identities
        are conservatively billed at full reserved_micro; overshoots or identity mismatches trip breaker!"""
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
                raise ValueError(f"Duplicate settlement refused for ({run_id}, {attempt_index}): state={cur_state}")

            u = usage or {}
            pt = u.get("prompt_tokens")
            ct = u.get("completion_tokens")
            rt = (u.get("completion_tokens_details") or {}).get("reasoning_tokens")
            pt_i = int(pt) if isinstance(pt, (int, float)) and pt >= 0 else -1
            ct_i = int(ct) if isinstance(ct, (int, float)) and ct >= 0 else -1
            rt_i = int(rt) if isinstance(rt, (int, float)) and rt >= 0 else 0

            tripped = False
            trip_reason = ""

            if is_free_local:
                charged_micro = 0
                final_state = "settled_free_local" if status == "ok" else f"fault_{status}"
            elif status == "timeout":
                charged_micro = reserved_micro
                final_state = "uncertain_timeout"
            elif status in ("interrupted", "stream_truncated", "transport_error"):
                charged_micro = reserved_micro
                final_state = "uncertain_interrupted"
            elif status.startswith("http_"):
                # Pre-dispatch client errors (400/401/403/429) vs ambiguous 5xx
                code = int(status.split("_", 1)[1]) if status.split("_", 1)[1].isdigit() else 500
                if code in (400, 401, 403, 404, 422, 429):
                    charged_micro = 0
                    final_state = f"rejected_{status}"
                else:
                    charged_micro = reserved_micro
                    final_state = f"uncertain_{status}"
            elif not obs:
                # Missing model identity on cloud -> conservative hold (cannot prove no downgrade!)
                charged_micro = reserved_micro
                final_state = "uncertain_missing_identity"
            elif set(obs) != {model_id}:
                # Observed model differs from requested model -> bill conservatively & trip breaker!
                charged_micro = reserved_micro
                final_state = "identity_mismatch"
                tripped = True
                trip_reason = f"Model identity mismatch on {run_id}#{attempt_index}: expected={model_id}, observed={obs}"
            elif pt_i <= 0 or ct_i <= 0:
                # Partial or missing usage on cloud -> conservative hold!
                charged_micro = reserved_micro
                final_state = "uncertain_partial_usage"
            else:
                pricing = (self.cfg.get("billing", {}).get("model_pricing_cny_per_mtok") or {})[model_id]
                actual_micro = math.ceil(pt_i * float(pricing["input"]) + ct_i * float(pricing["output"]))
                if actual_micro < 0:
                    charged_micro = reserved_micro
                    final_state = "uncertain_partial_usage"
                elif actual_micro > reserved_micro:
                    charged_micro = actual_micro
                    final_state = "bound_exceeded"
                    tripped = True
                    trip_reason = f"Cost overshoot on {run_id}#{attempt_index}: actual={actual_micro} > reserved={reserved_micro}"
                else:
                    charged_micro = actual_micro
                    final_state = "settled"

            if tripped:
                db.execute(
                    "UPDATE breaker SET tripped=1, reason=?, tripped_utc=? WHERE id=1",
                    (trip_reason, _utc()),
                )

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
                    note or trip_reason,
                    run_id,
                    attempt_index,
                ),
            )
        return {
            "run_id": run_id,
            "attempt_index": attempt_index,
            "reserved_micro": reserved_micro,
            "charged_micro": charged_micro,
            "state": final_state,
            "observed_models": obs,
            "breaker_tripped": tripped,
            "trip_reason": trip_reason,
        }

    def summary(self, *, chain_id: str | None = None) -> dict[str, Any]:
        with closing(sqlite3.connect(self.db_path, timeout=15)) as db:
            tripped, reason = db.execute("SELECT tripped, reason FROM breaker WHERE id=1").fetchone()
            if chain_id:
                rows = db.execute(
                    "SELECT state, COUNT(*), COALESCE(SUM(charged_micro), 0), COALESCE(SUM(COALESCE(prompt_tokens,0)+COALESCE(completion_tokens,0)), 0) "
                    "FROM tickets WHERE chain_id=? GROUP BY state",
                    (chain_id,),
                ).fetchall()
            else:
                rows = db.execute(
                    "SELECT state, COUNT(*), COALESCE(SUM(charged_micro), 0), COALESCE(SUM(COALESCE(prompt_tokens,0)+COALESCE(completion_tokens,0)), 0) "
                    "FROM tickets GROUP BY state"
                ).fetchall()
        by_state = {
            str(st): {"count": int(cnt), "micro_cny": int(mc), "cny": round(mc / 1_000_000.0, 6), "tokens": int(toks)}
            for st, cnt, mc, toks in rows
        }
        total_micro = sum(v["micro_cny"] for v in by_state.values())
        total_tokens = sum(v["tokens"] for v in by_state.values())
        total_calls = sum(v["count"] for v in by_state.values())
        cap = self.per_run_cap_micro if chain_id else self.global_cap_micro
        return {
            "db_path": str(self.db_path),
            "chain_id": chain_id,
            "breaker_tripped": bool(tripped),
            "breaker_reason": reason,
            "total_calls": total_calls,
            "total_tokens": total_tokens,
            "by_state": by_state,
            "total_conservative_micro": total_micro,
            "total_conservative_cny": round(total_micro / 1_000_000.0, 6),
            "cap_micro": cap,
            "remaining_micro": max(0, cap - total_micro),
            "remaining_cny": round(max(0, cap - total_micro) / 1_000_000.0, 6),
        }
