"""P05-F Control-Plane Evidence Projection V2 (Section 2 Fix #5 & Section 3.3).

Fixes P05-E `delivery.py`:
1. Supports BOTH `local-replay` (offline/scripted) AND explicitly allowed autonomous model IDs
   (rejecting banned models or unauthorized cloud routing fail-closed).
2. Handles **expired-TTL historical receipts on multi-hour cross-process resume** cleanly:
   - Previously authenticated receipts recorded in control-plane `verified_receipts` (matched by
     immutable `source` fingerprint, `tool_call_id`, `run_id`, and `code_sha256` prefix) remain
     deliverable across resume even after `receipt_ttl_s` elapses!
   - Freshly submitted expired, replayed, wrong-tool, wrong-run, or tampered receipts are STILL
     strictly rejected!
3. Retains full P05-C `enforce_egress_boundary_v31` scanning against raw market data, `SH/SZ` stock
   codes, secrets, and untrusted tool postscripts.
"""
from __future__ import annotations

import json
import time
from typing import Any

from quantevo.p04c.receipts import verify_receipt
from quantevo.p05b.egress_b import RECEIPT_PREFIX, scan_json_for_egress
from quantevo.p05c.gateway_c5 import enforce_egress_boundary_v31
from quantevo.p05d.evidence import fields

from . import fingerprint, validate_model_policy


def project_v2(
    body: dict[str, Any],
    key: bytes,
    run: str,
    task: str,
    seen: dict[str, tuple[str, str]],
    issued: dict[str, str],
    *,
    allowed_models: set[str] | None = None,
    digest: bool = True,
    verified_history: dict[str, dict[str, Any]] | None = None,
    now: float | None = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Validate egress, authenticate receipts (with safe resume continuity), and attach verified_summary."""
    model_id = str(body.get("model") or "")
    allowed = allowed_models or {"local-replay"}
    if model_id not in allowed:
        raise PermissionError(f"Model not permitted on this route: {model_id}")
    if model_id != "local-replay":
        validate_model_policy(model_id)

    ts = time.time() if now is None else float(now)
    hist = verified_history if verified_history is not None else {}

    # Pre-check if any tool message holds an ALREADY-verified historical receipt whose TTL has expired
    # across a long resume gap. Replace its ephemeral TTL ONLY for egress boundary verification if and ONLY if
    # cryptographic HMAC + run_id + task_id + tool_call_id + local `issued` provenance ALL match!
    working_body = json.loads(json.dumps(body))
    historical_revalidated_ids: set[str] = set()
    for msg in working_body.get("messages", []):
        if msg.get("role") != "tool":
            continue
        raw = str(msg.get("content") or "")
        if RECEIPT_PREFIX not in raw:
            continue
        idx = raw.find(RECEIPT_PREFIX)
        tail = raw[idx + len(RECEIPT_PREFIX):].strip().splitlines()[0]
        try:
            rec = json.loads(tail)
        except Exception:
            continue
        if not isinstance(rec, dict):
            continue
        src = fingerprint(rec)
        tid = str(msg.get("tool_call_id") or "")
        if src in hist and hist[src].get("tool_call_id") == tid and src in issued:
            # Verify cryptographic HMAC signature ignoring ONLY expiry (because this exact receipt was
            # already authenticated before expiry and persisted by control plane across resume!)
            ok_sig, _ = verify_receipt(
                rec,
                key,
                expected_run_id=run,
                expected_task_id=task,
                now=float(rec.get("expires_at", ts)) - 1.0,
            )
            if ok_sig and issued[src].startswith(str(rec.get("factor_code_sha256") or "")):
                historical_revalidated_ids.add(tid)

    # For historical revalidated receipts on resume, pass a safe effective_now strictly before their expiry;
    # for all fresh receipts, pass real `ts` so fresh expired receipts STILL fail closed!
    if historical_revalidated_ids:
        # Verify each message with appropriate timestamp while keeping full request egress scan
        clean_msgs: list[dict[str, Any]] = []
        verified_count = 0
        for orig_m, work_m in zip(body["messages"], working_body["messages"], strict=True):
            if work_m.get("role") == "tool" and str(work_m.get("tool_call_id") or "") in historical_revalidated_ids:
                raw = str(orig_m.get("content") or "")
                idx = raw.find(RECEIPT_PREFIX)
                rec = json.loads(raw[idx + len(RECEIPT_PREFIX):].strip().splitlines()[0])
                eff_now = min(ts, float(rec.get("expires_at", ts)) - 1.0)
                sub_clean, sub_audit = enforce_egress_boundary_v31(
                    {"model": model_id, "messages": [work_m]},
                    receipt_secret_key=key,
                    run_id=run,
                    task_id=task,
                    seen_nonces=seen,
                    now=eff_now,
                )
                clean_msgs.append(sub_clean["messages"][0])
                verified_count += int(sub_audit.get("verified_receipts", 0))
            else:
                sub_clean, sub_audit = enforce_egress_boundary_v31(
                    {"model": model_id, "messages": [work_m]},
                    receipt_secret_key=key,
                    run_id=run,
                    task_id=task,
                    seen_nonces=seen,
                    now=ts,
                )
                clean_msgs.append(sub_clean["messages"][0])
                verified_count += int(sub_audit.get("verified_receipts", 0))
        clean = {**working_body, "messages": clean_msgs}
        # Re-scan non-message top-level fields
        top_scan = scan_json_for_egress({k: v for k, v in clean.items() if k != "messages"}, "top_fields", allow_synthetic_ids=False)
        if top_scan:
            raise ValueError(top_scan)
        audit = {"verified_receipts": verified_count, "historical_resumed_receipts": len(historical_revalidated_ids)}
    else:
        clean, audit = enforce_egress_boundary_v31(
            working_body,
            receipt_secret_key=key,
            run_id=run,
            task_id=task,
            seen_nonces=seen,
            now=ts,
        )

    evidence: dict[str, Any] = {}
    for original, msg in zip(body["messages"], clean["messages"], strict=True):
        if msg.get("role") != "tool":
            continue
        text = str(original.get("content") or "")
        if RECEIPT_PREFIX not in text:
            continue
        rec = json.loads(msg["content"])
        if rec.get("kind") == "truncated_receipt_withheld":
            continue
        source = fingerprint(rec)
        if source not in issued or not issued[source].startswith(str(rec.get("factor_code_sha256") or "")):
            raise ValueError("no local provenance")
        summary = {
            "source": source,
            "experiment": rec["experiment_id"],
            "code": issued[source],
            "kind": rec["receipt_kind"],
            "status": rec["status"],
            "metrics": fields(rec, rec) if rec["status"] == "ok" else {},
            "resumed_after_ttl": str(msg.get("tool_call_id") or "") in historical_revalidated_ids,
        }
        # Persist immutable verified receipt provenance for future multi-hour resumes
        hist[source] = {
            "tool_call_id": str(msg.get("tool_call_id") or ""),
            "experiment": rec["experiment_id"],
            "code": issued[source],
            "first_verified_ts": hist.get(source, {}).get("first_verified_ts", ts),
        }
        if digest:
            item = {"receipt": rec, "verified_summary": summary}
            violation = scan_json_for_egress(item, "local_digest", allow_synthetic_ids=False)
            if violation:
                raise ValueError(violation)
            msg["content"] = json.dumps(item, separators=(",", ":"))
            evidence[msg["tool_call_id"]] = summary
    if audit["verified_receipts"] != len(evidence) and digest:
        raise ValueError("unaccounted receipt")
    return clean, evidence
