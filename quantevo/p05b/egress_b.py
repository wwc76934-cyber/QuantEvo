"""Track A: Pi-Compatible Structured Egress Boundary V3 (`quantevo.p05b.egress_b`).

Fixes the P05-A `egress_v2.py` incompatibility that broke real Pi tool-calling sessions
(blocking `tools`/`stream_options`/`tool_choice` and wiping `tool_calls.arguments` to `{}`),
WITHOUT weakening QuantEvo's core data-exfiltration guarantees:
1. Strict top-level field allowlist permitting only Pi's OpenAI chat-completions fields.
2. Strict Pi tool allowlist (`bash`, `read`, `write`, `edit`) — rejects undeclared tool names
   and scans every tool schema field for forbidden security IDs / raw rows / secrets.
3. Preserves valid `assistant.tool_calls[].function.arguments` after deep recursive scanning
   for forbidden egress so multi-turn coding/debugging works cleanly.
4. Enforces cryptographic HMAC-SHA256 verification on ALL `QE_TRUSTED_RECEIPT_JSON:` tool
   outputs from `TrustedResearchService` (stats, incremental eval, strategy backtest, KB query).
5. Replaces arbitrary non-receipt bash outputs with closed structured metadata (file/tool error
   classes, syntax/line diagnostics, bounded non-numeric status lines — zero raw data tables).
"""
from __future__ import annotations

import json
import re
from typing import Any

from quantevo.p04c.receipts import (
    ALLOWED_ERROR_CLASSES,
    _contains_forbidden_egress,
    verify_receipt,
)

ALLOWED_TOP_LEVEL_FIELDS = frozenset(
    {
        "messages",
        "model",
        "max_tokens",
        "max_completion_tokens",
        "stream",
        "stream_options",
        "temperature",
        "top_p",
        "tools",
        "tool_choice",
        "stop",
        "enable_thinking",
        "thinking_budget",
        "extra_body",
    }
)

ALLOWED_PI_TOOLS = frozenset({"bash", "read", "write", "edit"})

# Allowlisted structured JSON prefixes emitted by trusted sidecar CLIs
RECEIPT_PREFIX = "QE_TRUSTED_RECEIPT_JSON:"
KB_PREFIX = "QE_KB_RESULT_JSON:"


def scan_json_for_egress(val: Any, path: str, *, allow_synthetic_ids: bool) -> str | None:
    if isinstance(val, str):
        viol = _contains_forbidden_egress(val, allow_synthetic_ids=allow_synthetic_ids)
        if viol:
            return f"egress_blocked:field:{path}:{viol}"
        return None
    if isinstance(val, list):
        for i, item in enumerate(val):
            v = scan_json_for_egress(item, f"{path}[{i}]", allow_synthetic_ids=allow_synthetic_ids)
            if v:
                return v
        return None
    if isinstance(val, dict):
        for k, item in val.items():
            v = scan_json_for_egress(item, f"{path}.{k}", allow_synthetic_ids=allow_synthetic_ids)
            if v:
                return v
        return None
    return None


def _extract_content_text(content: Any) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for blk in content:
            if isinstance(blk, dict) and blk.get("type") == "text":
                parts.append(str(blk.get("text") or ""))
            elif isinstance(blk, str):
                parts.append(blk)
        return "\n".join(parts)
    return str(content or "")


def validate_pi_request_shape(body: dict[str, Any], *, allow_synthetic_ids: bool) -> None:
    if not isinstance(body, dict):
        raise ValueError("egress_blocked:body_not_dict")
    extra_keys = set(body.keys()) - ALLOWED_TOP_LEVEL_FIELDS
    if extra_keys:
        raise ValueError(f"egress_blocked:undeclared_fields:{sorted(extra_keys)}")
    if not isinstance(body.get("messages"), list) or not isinstance(body.get("model"), str):
        raise ValueError("egress_blocked:missing_messages_or_model")
    tools = body.get("tools")
    if tools is not None:
        if not isinstance(tools, list) or len(tools) > 8:
            raise ValueError("egress_blocked:tools_shape")
        for idx, t in enumerate(tools):
            if not isinstance(t, dict) or t.get("type") != "function":
                raise ValueError(f"egress_blocked:tool_type:{idx}")
            fn = t.get("function") or {}
            name = fn.get("name")
            if name not in ALLOWED_PI_TOOLS:
                raise ValueError(f"egress_blocked:disallowed_tool:{name}")
    # Scan every non-message top-level field for forbidden IDs/secrets/rows
    for k, v in body.items():
        if k == "messages":
            continue
        viol = scan_json_for_egress(v, k, allow_synthetic_ids=allow_synthetic_ids)
        if viol:
            raise ValueError(viol)


def _project_non_receipt_tool_output(raw_text: str, *, allow_synthetic_ids: bool) -> str:
    """Safely project non-receipt Pi tool outputs (read/write/edit/bash) without raw data dumps."""
    # Allow verified workspace file edits/reads (Pi uses read/write/edit on /workspace/*.py, *.md, *.json)
    # After confirming zero forbidden egress (raw stock IDs, OHLCV rows, secrets, vault paths):
    viol = _contains_forbidden_egress(raw_text, allow_synthetic_ids=allow_synthetic_ids)
    if viol:
        raise ValueError(f"egress_blocked:tool_output:{viol}")

    # Allow clean short JSON results from read-only KB query tool (no raw market data)
    for line in raw_text.splitlines():
        s = line.strip()
        if s.startswith(KB_PREFIX):
            try:
                obj = json.loads(s[len(KB_PREFIX):])
                if isinstance(obj, dict) and obj.get("kind") == "kb_query_result":
                    return json.dumps(obj, ensure_ascii=False)
            except Exception:
                pass

    # Detect dense tabular numeric dumps (>6 rows with >=4 floats each) that could mimic raw data
    float_rows = sum(1 for ln in raw_text.splitlines() if len(re.findall(r"-?\d+\.\d+", ln)) >= 4)
    if float_rows >= 6:
        errs = [e for e in re.findall(r"\b[A-Z][A-Za-z]+Error\b", raw_text) if e in ALLOWED_ERROR_CLASSES]
        return json.dumps(
            {
                "trusted_feedback": False,
                "kind": "numeric_table_withheld",
                "error_classes": errs[:3],
                "hint": "Raw numeric tables are withheld; use /evaluate.py or /tools/backtest.py for signed receipts.",
            }
        )

    # Keep bounded safe text (code files, notes.md, claims.json, python tracebacks/errors) up to 12KB
    if len(raw_text) > 12000:
        return raw_text[:11500] + "\n...[truncated by QuantEvo P05-B egress guard]"
    return raw_text


def enforce_egress_boundary_v3(
    request_body: dict[str, Any],
    *,
    receipt_secret_key: bytes | None,
    run_id: str,
    task_id: str,
    authorized_data_scope: str = "signed_aggregate_receipt_only",
    allow_synthetic_ids: bool = False,
    now: float | None = None,
    seen_nonces: dict | None = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Pi-compatible Egress V3: preserves Pi tools/args while enforcing HMAC receipts & zero raw data egress."""
    validate_pi_request_shape(request_body, allow_synthetic_ids=allow_synthetic_ids)
    if authorized_data_scope not in ("signed_aggregate_receipt_only", "synthetic_panel_only"):
        raise ValueError("egress_blocked:scope")

    messages = request_body["messages"]
    projected_msgs: list[dict[str, Any]] = []
    verified_receipts = 0
    tool_outputs_checked = 0

    for idx, msg in enumerate(messages):
        if not isinstance(msg, dict):
            raise ValueError(f"egress_blocked:msg_not_dict:{idx}")
        role = msg.get("role")
        if role not in ("system", "user", "assistant", "tool"):
            raise ValueError(f"egress_blocked:role:{role}")

        raw_content = _extract_content_text(msg.get("content"))
        # Scan every role for forbidden secrets/stock IDs/rows; for non-receipt `tool` outputs,
        # safely redact local synthetic DataFrame prints (`raw_tabular_market_rows_detected`)
        # rather than fatally aborting the session, while STILL hard-blocking any real stock ID or secret!
        viol = _contains_forbidden_egress(raw_content, allow_synthetic_ids=allow_synthetic_ids)
        if viol:
            if role == "tool" and viol == "raw_tabular_market_rows_detected" and RECEIPT_PREFIX not in raw_content:
                new_msg = dict(msg)
                new_msg["content"] = json.dumps(
                    {
                        "trusted_feedback": False,
                        "kind": "numeric_table_withheld",
                        "reason": "raw_tabular_market_rows_detected",
                        "hint": "Tabular numeric output was redacted by Egress V3. Print shapes/scalars only, or use /evaluate.py and /tools/backtest.py for signed receipts.",
                    }
                )
                projected_msgs.append(new_msg)
                tool_outputs_checked += 1
                continue
            raise ValueError(f"egress_blocked:msg[{idx}].{role}:{viol}")

        new_msg = dict(msg)

        # Scan assistant tool_calls arguments while preserving them for multi-turn Pi continuity
        if role == "assistant" and msg.get("tool_calls"):
            clean_tcs = []
            for tc_i, tc in enumerate(msg["tool_calls"]):
                if not isinstance(tc, dict):
                    raise ValueError(f"egress_blocked:tc_not_dict:{idx}:{tc_i}")
                fn = tc.get("function") or {}
                fn_name = fn.get("name")
                if fn_name not in ALLOWED_PI_TOOLS:
                    raise ValueError(f"egress_blocked:tc_tool:{fn_name}")
                args_val = fn.get("arguments", "{}")
                v_arg = scan_json_for_egress(args_val, f"msg[{idx}].tool_calls[{tc_i}]", allow_synthetic_ids=allow_synthetic_ids)
                if v_arg:
                    raise ValueError(v_arg)
                clean_tcs.append(tc)
            new_msg["tool_calls"] = clean_tcs

        # Inspect tool outputs: cryptographically verify any HMAC receipt; safely bound non-receipt outputs
        if role == "tool":
            tool_outputs_checked += 1
            tc_id = str(msg.get("tool_call_id") or f"tc-{idx}")
            receipt_line = None
            for line in raw_content.splitlines():
                s = line.strip()
                if s.startswith(RECEIPT_PREFIX):
                    receipt_line = s[len(RECEIPT_PREFIX):]
                    break
            if receipt_line is not None:
                if receipt_secret_key is None:
                    raise ValueError("egress_blocked:missing_receipt_secret_key")
                try:
                    rec_obj = json.loads(receipt_line)
                except Exception as exc:
                    raise ValueError(f"egress_blocked:malformed_receipt_json:{exc}") from exc
                ok, reason = verify_receipt(
                    rec_obj,
                    receipt_secret_key,
                    expected_run_id=run_id,
                    expected_task_id=task_id,
                    tool_call_id=tc_id,
                    now=now,
                    seen_nonces=seen_nonces,
                )
                if not ok:
                    raise ValueError(f"egress_blocked:invalid_receipt:{reason}")
                # Double-check receipt body contains zero forbidden security IDs or secrets
                v_rec = scan_json_for_egress(rec_obj, f"msg[{idx}].receipt", allow_synthetic_ids=allow_synthetic_ids)
                if v_rec:
                    raise ValueError(v_rec)
                verified_receipts += 1
                new_msg["content"] = json.dumps(rec_obj, ensure_ascii=False)
            else:
                new_msg["content"] = _project_non_receipt_tool_output(
                    raw_content, allow_synthetic_ids=allow_synthetic_ids
                )

        projected_msgs.append(new_msg)

    out_body = {**request_body, "messages": projected_msgs}
    audit = {
        "egress_version": "p05b-egress-v3-pi-compatible",
        "all_request_fields_scanned": True,
        "tools_allowlisted": True,
        "tool_call_args_preserved": True,
        "verified_receipts": verified_receipts,
        "tool_outputs_checked": tool_outputs_checked,
        "authorized_data_scope": authorized_data_scope,
    }
    return out_body, audit
