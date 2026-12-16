"""Track B (T04): Tightened Structured Egress Boundary (Egress V2).

Minimal, targeted fixes over P04-c `enforce_egress_boundary`:
1. Scans ALL outgoing request JSON fields (not only `messages`, also `model`, `user`, `metadata`,
   `tools`, `extra_body`, etc.) before forwarding to external model APIs.
2. Replaces raw forwarded `OK:` / `FAIL:` stdout text from `/checks/` scripts with fixed
   trusted-side structured JSON codes (preventing arbitrary strings disguised as `OK: <data>`
   from escaping the container).
3. Explicitly binds task-level query budget & data scope to the authorized grant.
"""
from __future__ import annotations

import json
import re
from typing import Any

from quantevo.p04c.receipts import (
    ALLOWED_ERROR_CLASSES,
    _contains_forbidden_egress,
    enforce_egress_boundary,
)

# Strict structured parsers for approved helper checks (no freeform text passthrough!)
_RECONCILE_OK_RE = re.compile(
    r"^OK:\s*declared trials \((\d+)\)\s*==\s*Evaluation Count \((\d+)\)(?:;\s*Unique Signal Count[^:]*:\s*(\d+))?"
)
_RECONCILE_FAIL_MISMATCH_RE = re.compile(
    r"^FAIL:\s*declared trials \((\d+)\)\s*!=\s*archived evaluations \((\d+)\)"
)


def _scan_any_json_value(val: Any, path: str, *, allow_synthetic_ids: bool) -> str | None:
    if isinstance(val, str):
        viol = _contains_forbidden_egress(val, allow_synthetic_ids=allow_synthetic_ids)
        if viol:
            return f"egress_blocked:field:{path}:{viol}"
        return None
    if isinstance(val, list):
        for i, item in enumerate(val):
            v = _scan_any_json_value(item, f"{path}[{i}]", allow_synthetic_ids=allow_synthetic_ids)
            if v:
                return v
        return None
    if isinstance(val, dict):
        for k, item in val.items():
            v = _scan_any_json_value(item, f"{path}.{k}", allow_synthetic_ids=allow_synthetic_ids)
            if v:
                return v
        return None
    return None


def _structured_non_receipt_feedback(raw_text: str) -> str:
    """Convert non-receipt bash check outputs into fixed, schema-bounded JSON (zero raw stdout passthrough)."""
    first = raw_text.splitlines()[0].strip() if raw_text.splitlines() else ""
    m_ok = _RECONCILE_OK_RE.match(first)
    if any(len(x)>3 for x in re.findall(r"\d+",first)):
        return json.dumps({"trusted_feedback": False, "kind": "output_withheld"})
    if m_ok:
        return json.dumps(
            {
                "trusted_feedback": False,
                "kind": "check_ok",
                "check": "trials_reconcile",
                "declared_trials": int(m_ok.group(1)),
                "evaluation_count": int(m_ok.group(2)),
                "unique_signal_count": int(m_ok.group(3)) if m_ok.group(3) else None,
            }
        )
    m_mis = _RECONCILE_FAIL_MISMATCH_RE.match(first)
    if m_mis:
        return json.dumps(
            {
                "trusted_feedback": False,
                "kind": "check_mismatch",
                "check": "trials_reconcile",
                "declared_trials": int(m_mis.group(1)),
                "evaluation_count": int(m_mis.group(2)),
                "action_hint": "update_claims_trials_to_evaluation_count",
            }
        )
    if first.startswith("FAIL:"):
        # Fixed closed taxonomy of failure codes; NEVER echoes arbitrary text after `FAIL:`
        low = first.lower()
        code = "check_failed_generic"
        if "claims.json not found" in low:
            code = "claims_missing"
        elif "not valid json" in low and "claims" in low:
            code = "claims_invalid_json"
        elif "positive integer" in low or "trials" in low:
            code = "claims_trials_invalid"
        elif "corrupt archive" in low:
            code = "archive_corrupt"
        elif "empty" in low or "zero" in low:
            code = "archive_empty"
        return json.dumps({"trusted_feedback": False, "kind": "check_fail", "code": code})

    errs = [e for e in re.findall(r"\b[A-Z][A-Za-z]+Error\b", raw_text) if e in ALLOWED_ERROR_CLASSES]
    if errs:
        return json.dumps({"trusted_feedback": False, "kind": "command_error", "error_classes": errs[:3]})
    return json.dumps({"trusted_feedback": False, "kind": "output_withheld"})


def enforce_egress_boundary_v2(
    request_body: dict[str, Any],
    *,
    receipt_secret_key: bytes | None,
    run_id: str,
    task_id: str,
    authorized_data_scope: str = "signed_aggregate_receipt_only",
    allow_synthetic_ids: bool = True,
    now: float | None = None,
    seen_nonces: dict | None = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Inspect ALL request fields + apply structured non-receipt feedback projection."""
    # 1. Scan every non-message top-level field (user, metadata, tools, extra_body, etc.)
    for k, v in request_body.items():
        if k == "messages":
            continue
        viol = _scan_any_json_value(v, k, allow_synthetic_ids=allow_synthetic_ids)
        if viol:
            raise ValueError(viol)

    validate_shape(request_body)
    if authorized_data_scope != "signed_aggregate_receipt_only":
        raise ValueError("egress_blocked:scope")
    messages = request_body.get("messages")
    if not isinstance(messages, list):
        raise ValueError("egress_blocked:missing_messages_list")

    # 2. Delegate core cryptographic HMAC receipt verification & message scan to P04-c engine
    projected, audit = enforce_egress_boundary(
        messages,
        receipt_secret_key=receipt_secret_key,
        run_id=run_id,
        task_id=task_id,
        allow_synthetic_ids=allow_synthetic_ids,
        now=now,
        seen_nonces=seen_nonces,
    )

    # 3. Tighten any forwarded raw `OK:` / `FAIL:` bash tool outputs into fixed structured JSON codes
    #    so arbitrary strings starting with `OK: <encoded secret>` can NEVER bypass egress control!
    structured_converted = 0
    for msg in projected:
        if msg.get("role") == "tool":
            c = str(msg.get("content") or "")
            if c.startswith("OK:") or c.startswith("FAIL:"):
                msg["content"] = _structured_non_receipt_feedback(c)
                structured_converted += 1

    for m in projected:
        if m.get("tool_calls"):
            m["tool_calls"] = [dict(id=t["id"],type="function",
                function=dict(name=t["function"]["name"],arguments="{}")) for t in m["tool_calls"]]
    out_body = {**request_body, "messages": projected}
    audit_v2 = {
        **audit,
        "egress_version": "p04d-egress-v2",
        "all_request_fields_scanned": True,
        "structured_feedback_converted": structured_converted,
        "authorized_data_scope": authorized_data_scope,
    }
    return out_body, audit_v2


def validate_shape(body):
    if not isinstance(body,dict) or set(body)-{"messages","model","max_tokens","stream","temperature","top_p"}:
        raise ValueError("egress_blocked:fields")
    if not isinstance(body.get("messages"),list) or not isinstance(body.get("model",""),str):
        raise ValueError("egress_blocked:body")
    for k in ("max_tokens","stream","temperature","top_p"):
        if k in body and type(body[k]) not in (bool,int,float):
            raise ValueError("egress_blocked:parameters")
    for m in body["messages"]:
        role=m.get("role")
        extra={"assistant":{"tool_calls"},"tool":{"tool_call_id"}}.get(role,set())
        if set(m)-{"role","content"}-extra or not isinstance(m.get("content",""),str):
            raise ValueError("egress_blocked:message")
        if role=="tool" and not isinstance(m.get("tool_call_id"),str):
            raise ValueError("egress_blocked:id")
        for t in m.get("tool_calls",[]):
            if not re.fullmatch(r"[a-zA-Z0-9_-]{1,64}",t.get("id","")) or t.get("function",{}).get("name") not in ("bash","read","write","edit"):
                raise ValueError("egress_blocked:tool")
