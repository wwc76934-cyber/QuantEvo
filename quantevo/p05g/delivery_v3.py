"""P05-G Egress-Scope-Bound Control-Plane Projection V3 (Section 3.4 #1 & #2).

Binds `egress_scope` (`signed_aggregate_only` vs `synthetic_only`) directly into request projection:
- Under `synthetic_only`: HARD-BLOCKS any receipt whose `panel_kind != 'synthetic'` so real CSI500
  derived statistics can NEVER leak out even if a real receipt somehow entered the workspace!
- Under `signed_aggregate_only`: enforces `allow_synthetic_ids=False` (real SH/SZ stock codes & raw
  market data strictly hard-blocked) while allowing signed aggregate receipts.
- Preserves verified historical receipts across multi-hour TTL resume while hard-blocking fresh
  expired, tampered, wrong-run, or wrong-tool receipts.
"""
from __future__ import annotations

import json
import time
from typing import Any

from quantevo.p04c.receipts import verify_receipt
from quantevo.p05b.egress_b import RECEIPT_PREFIX, scan_json_for_egress
from quantevo.p05c.gateway_c5 import enforce_egress_boundary_v31
from quantevo.p05d.evidence import fields

from . import EGRESS_SCOPES, fingerprint, validate_model_policy


def _extract_receipt_line(text: str) -> str | None:
    """Match the exact line-start contract of enforce_egress_boundary_v31 (so `cat /evaluate.py` doesn't false-trigger)."""
    for ln in text.splitlines():
        s = ln.strip()
        if s.startswith(RECEIPT_PREFIX):
            return s[len(RECEIPT_PREFIX):]
    return None


def project_v3(
    body: dict[str, Any],
    key: bytes,
    run: str,
    task: str,
    seen: dict[str, tuple[str, str]],
    issued: dict[str, str],
    *,
    egress_scope: str = "signed_aggregate_only",
    allowed_models: set[str] | None = None,
    digest: bool = True,
    verified_history: dict[str, dict[str, Any]] | None = None,
    now: float | None = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    if egress_scope not in EGRESS_SCOPES:
        raise ValueError(f"Unknown egress_scope: {egress_scope}")
    model_id = str(body.get("model") or "")
    allowed = allowed_models or {"local-replay"}
    if model_id not in allowed:
        raise PermissionError(f"Model not permitted on this route: {model_id}")
    if model_id != "local-replay":
        validate_model_policy(model_id)

    allow_synth = egress_scope == "synthetic_only"
    ts = time.time() if now is None else float(now)
    hist = verified_history if verified_history is not None else {}

    working_body = json.loads(json.dumps(body))
    historical_revalidated_ids: set[str] = set()
    for msg in working_body.get("messages", []):
        if msg.get("role") != "tool":
            continue
        raw = str(msg.get("content") or "")
        tail = _extract_receipt_line(raw)
        if tail is None:
            continue
        try:
            rec = json.loads(tail)
        except Exception:
            continue
        if not isinstance(rec, dict):
            continue
        # Section 3.4 #1: synthetic_only MUST NEVER transmit real market derived receipts!
        if egress_scope == "synthetic_only" and rec.get("panel_kind") != "synthetic":
            raise PermissionError(
                f"synthetic_only egress violation: refused non-synthetic receipt (panel_kind={rec.get('panel_kind')!r})"
            )
        src = fingerprint(rec)
        tid = str(msg.get("tool_call_id") or "")
        if src in hist and hist[src].get("tool_call_id") == tid and src in issued:
            ok_sig, _ = verify_receipt(
                rec,
                key,
                expected_run_id=run,
                expected_task_id=task,
                now=float(rec.get("expires_at", ts)) - 1.0,
            )
            if ok_sig and issued[src].startswith(str(rec.get("factor_code_sha256") or "")):
                historical_revalidated_ids.add(tid)

    if historical_revalidated_ids:
        clean_msgs: list[dict[str, Any]] = []
        verified_count = 0
        for orig_m, work_m in zip(body["messages"], working_body["messages"], strict=True):
            if work_m.get("role") == "tool" and str(work_m.get("tool_call_id") or "") in historical_revalidated_ids:
                raw = str(orig_m.get("content") or "")
                tail = _extract_receipt_line(raw) or ""
                rec = json.loads(tail)
                eff_now = min(ts, float(rec.get("expires_at", ts)) - 1.0)
                sub_clean, sub_audit = enforce_egress_boundary_v31(
                    {"model": model_id, "messages": [work_m]},
                    receipt_secret_key=key,
                    run_id=run,
                    task_id=task,
                    seen_nonces=seen,
                    allow_synthetic_ids=allow_synth,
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
                    allow_synthetic_ids=allow_synth,
                    now=ts,
                )
                clean_msgs.append(sub_clean["messages"][0])
                verified_count += int(sub_audit.get("verified_receipts", 0))
        clean = {**working_body, "messages": clean_msgs}
        top_scan = scan_json_for_egress(
            {k: v for k, v in clean.items() if k != "messages"},
            "top_fields",
            allow_synthetic_ids=allow_synth,
        )
        if top_scan:
            raise ValueError(top_scan)
        audit = {"verified_receipts": verified_count}
    else:
        clean, audit = enforce_egress_boundary_v31(
            working_body,
            receipt_secret_key=key,
            run_id=run,
            task_id=task,
            seen_nonces=seen,
            allow_synthetic_ids=allow_synth,
            now=ts,
        )

    evidence: dict[str, Any] = {}
    for original, msg in zip(body["messages"], clean["messages"], strict=True):
        if msg.get("role") != "tool":
            continue
        text = str(original.get("content") or "")
        if _extract_receipt_line(text) is None:
            continue
        rec = json.loads(msg["content"])
        if rec.get("kind") == "truncated_receipt_withheld":
            continue
        if egress_scope == "synthetic_only" and rec.get("panel_kind") != "synthetic":
            raise PermissionError("synthetic_only egress violation on projected receipt")
        source = fingerprint(rec)
        if source not in issued or not issued[source].startswith(str(rec.get("factor_code_sha256") or "")):
            raise ValueError("no local provenance")
        summary = {
            "source": source,
            "experiment": rec["experiment_id"],
            "code": issued[source],
            "kind": rec["receipt_kind"],
            "panel_kind": rec.get("panel_kind"),
            "status": rec["status"],
            "metrics": fields(rec, rec) if rec["status"] == "ok" else {},
            "resumed_after_ttl": str(msg.get("tool_call_id") or "") in historical_revalidated_ids,
        }
        hist[source] = {
            "tool_call_id": str(msg.get("tool_call_id") or ""),
            "experiment": rec["experiment_id"],
            "code": issued[source],
            "first_verified_ts": hist.get(source, {}).get("first_verified_ts", ts),
        }
        if digest:
            item = {"receipt": rec, "verified_summary": summary}
            violation = scan_json_for_egress(item, "local_digest", allow_synthetic_ids=allow_synth)
            if violation:
                raise ValueError(violation)
            msg["content"] = json.dumps(item, separators=(",", ":"))
            evidence[msg["tool_call_id"]] = summary
    if audit["verified_receipts"] != len(evidence) and digest:
        raise ValueError("unaccounted receipt")
    return clean, evidence
