"""P05-C Hardened Pi-Compatible Egress & Gateway (`quantevo.p05c.gateway_c5`).

100% stdlib-only at import time so it executes inside the minimal `python:3.12-slim` gateway image.
Upgrades `quantevo.p05b.gateway_b` WITHOUT touching any P01–P05-B file:
1. Isolated SQLite ledger `.lab/p05c/ledger/p05c.db` with hard cap `31.55 CNY` (strictly
   within P05-B's remaining authorized budget).
2. Hard model denylist blocking `DeepSeek-V3.2` (`deepseek-ai/DeepSeek-V3.2` and `Pro/...`)
   per P05-C Section 2.4 so it can NEVER be invoked even by misconfiguration or fallback.
3. Egress V3.1 fix (Track A1 Engineering Fix — NOT RSI!):
   - If a non-receipt `tool` message contains a truncated half-JSON `QE_TRUSTED_RECEIPT_JSON:`
     line (e.g. from an accidental `head -c` preview), safely redacts ONLY that truncated
     preview into `{"trusted_feedback": false, "kind": "truncated_receipt_withheld", ...}`
     rather than crashing the whole session with HTTP 400, while STILL hard-blocking any
     complete forged, tampered, expired, run-mismatched, or replayed HMAC receipt, any real
     `SH/SZ` stock identifier, and any secret token!
"""
from __future__ import annotations

import io
import json
import os
import secrets
import subprocess
import time
from pathlib import Path
from typing import Any

from quantevo.p04c import gateway_c as _gw_c
from quantevo.p04c.budget import BookV3
from quantevo.p04c.gateway_c import GatewayRuntimeC
from quantevo.p04c.receipts import _contains_forbidden_egress, verify_receipt
from quantevo.p05b.egress_b import (
    ALLOWED_PI_TOOLS,
    RECEIPT_PREFIX,
    _extract_content_text,
    _project_non_receipt_tool_output,
    scan_json_for_egress,
    validate_pi_request_shape,
)
from quantevo.p05b.gateway_b import make_handler_b

BANNED_V32_IDS = frozenset({"deepseek-ai/DeepSeek-V3.2", "Pro/deepseek-ai/DeepSeek-V3.2"})


def enforce_egress_boundary_v31(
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
    """Egress V3.1: Pi-compatible + safe truncated-receipt redaction + zero-tolerance HMAC/ID/secret enforcement."""
    validate_pi_request_shape(request_body, allow_synthetic_ids=allow_synthetic_ids)
    if authorized_data_scope not in ("signed_aggregate_receipt_only", "synthetic_panel_only"):
        raise ValueError("egress_blocked:scope")

    messages = request_body["messages"]
    projected_msgs: list[dict[str, Any]] = []
    verified_receipts = 0
    truncated_redacted = 0
    tool_outputs_checked = 0

    for idx, msg in enumerate(messages):
        if not isinstance(msg, dict):
            raise ValueError(f"egress_blocked:msg_not_dict:{idx}")
        role = msg.get("role")
        if role not in ("system", "user", "assistant", "tool"):
            raise ValueError(f"egress_blocked:role:{role}")

        raw_content = _extract_content_text(msg.get("content"))
        viol = _contains_forbidden_egress(raw_content, allow_synthetic_ids=allow_synthetic_ids)
        if viol:
            if role == "tool" and viol == "raw_tabular_market_rows_detected" and RECEIPT_PREFIX not in raw_content:
                new_msg = dict(msg)
                new_msg["content"] = json.dumps(
                    {
                        "trusted_feedback": False,
                        "kind": "numeric_table_withheld",
                        "reason": "raw_tabular_market_rows_detected",
                        "hint": "Tabular numeric output redacted. Print scalars/shapes or use /evaluate.py and /tools/backtest.py.",
                    }
                )
                projected_msgs.append(new_msg)
                tool_outputs_checked += 1
                continue
            raise ValueError(f"egress_blocked:msg[{idx}].{role}:{viol}")

        new_msg = dict(msg)
        if role == "assistant" and msg.get("tool_calls"):
            clean_tcs = []
            for tc_i, tc in enumerate(msg["tool_calls"]):
                if not isinstance(tc, dict):
                    raise ValueError(f"egress_blocked:tc_not_dict:{idx}:{tc_i}")
                fn = tc.get("function") or {}
                fn_name = fn.get("name")
                if fn_name not in ALLOWED_PI_TOOLS:
                    raise ValueError(f"egress_blocked:tc_tool:{fn_name}")
                v_arg = scan_json_for_egress(fn.get("arguments", "{}"), f"msg[{idx}].tool_calls[{tc_i}]", allow_synthetic_ids=allow_synthetic_ids)
                if v_arg:
                    raise ValueError(v_arg)
                clean_tcs.append(tc)
            new_msg["tool_calls"] = clean_tcs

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
                except json.JSONDecodeError:
                    # Track A1 engineering fix: a truncated partial JSON line (missing closing brace)
                    # is safely redacted to a fixed warning instead of fatally aborting the session.
                    if not receipt_line.rstrip().endswith("}"):
                        truncated_redacted += 1
                        new_msg["content"] = json.dumps(
                            {
                                "trusted_feedback": False,
                                "kind": "truncated_receipt_withheld",
                                "hint": "Truncated QE_TRUSTED_RECEIPT_JSON output was withheld. Run /evaluate.py directly or read .qe_archive/experiments.jsonl instead of head/tail -c.",
                            }
                        )
                        projected_msgs.append(new_msg)
                        continue
                    raise ValueError("egress_blocked:malformed_receipt_json")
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
                v_rec = scan_json_for_egress(rec_obj, f"msg[{idx}].receipt", allow_synthetic_ids=allow_synthetic_ids)
                if v_rec:
                    raise ValueError(v_rec)
                verified_receipts += 1
                new_msg["content"] = json.dumps(rec_obj, ensure_ascii=False)
            else:
                new_msg["content"] = _project_non_receipt_tool_output(raw_content, allow_synthetic_ids=allow_synthetic_ids)

        projected_msgs.append(new_msg)

    out_body = {**request_body, "messages": projected_msgs}
    audit = {
        "egress_version": "p05c-egress-v3.1",
        "all_request_fields_scanned": True,
        "tools_allowlisted": True,
        "tool_call_args_preserved": True,
        "verified_receipts": verified_receipts,
        "truncated_receipts_redacted": truncated_redacted,
        "tool_outputs_checked": tool_outputs_checked,
        "authorized_data_scope": authorized_data_scope,
    }
    return out_body, audit


def _egress_v31_messages(
    messages: list[dict],
    *,
    receipt_secret_key: bytes | None,
    run_id: str,
    task_id: str,
    allow_synthetic_ids: bool = False,
    now: float | None = None,
    seen_nonces: dict | None = None,
) -> tuple[list[dict], dict]:
    scope_tag = "synthetic_panel_only" if allow_synthetic_ids else "signed_aggregate_receipt_only"
    body, audit = enforce_egress_boundary_v31(
        {"model": "pi-session", "messages": messages},
        receipt_secret_key=receipt_secret_key,
        run_id=run_id,
        task_id=task_id,
        authorized_data_scope=scope_tag,
        allow_synthetic_ids=allow_synthetic_ids,
        now=now,
        seen_nonces=seen_nonces,
    )
    return body["messages"], audit


class ScopedBook(BookV3):
    def reserve_for_request(self, **kwargs):
        import sqlite3
        try:
            return super().reserve_for_request(**kwargs)
        except sqlite3.IntegrityError as exc:
            if str(exc)=="task_attempt_budget_exhausted":
                raise ValueError(str(exc)) from exc
            raise


class GatewayRuntimeC5(GatewayRuntimeC):
    """Isolated P05-C Gateway runtime backed strictly by `.lab/p05c/ledger/p05c.db` with hard V3.2 ban."""

    def __init__(self, **kwargs):
        cfg = kwargs.get("cfg") or {}
        for mid in cfg.get("allowed_models") or []:
            if mid in BANNED_V32_IDS:
                raise PermissionError(f"P05-C Section 2.4 forbids DeepSeek-V3.2: {mid}")
        super().__init__(**kwargs)
        p04c_tmp = self.ledger_dir / "p04c.db"
        if p04c_tmp.is_file() and p04c_tmp.stat().st_size <= 32768:
            try:
                p04c_tmp.unlink()
            except OSError:
                pass
        model_id = self.cfg["allowed_models"][0]
        prices = self.cfg["prices_cny_per_mtok"][model_id]
        self.book = ScopedBook(
            self.ledger_dir / "p05c.db",
            self.cfg["strict"],
            stage_cap_cny=float(self.cfg["stage_cap_cny"]),
            price_input=prices["input"],
            price_output=prices["output"],
            cooldown_threshold=self.cfg.get("cooldown_threshold", 3),
            cooldown_window_s=self.cfg.get("cooldown_window_s", 120.0),
            cooldown_duration_s=self.cfg.get("cooldown_duration_s", 10.0),
        )
        self.book.recover_after_restart()


def make_handler_c5(rt: GatewayRuntimeC5):
    BaseP05bHandler = make_handler_b(rt)  # type: ignore[arg-type]
    # Override message projector to Egress V3.1 AFTER make_handler_b sets V3
    _gw_c.enforce_egress_boundary = _egress_v31_messages
    return BaseP05bHandler


def start_docker_gateway_c5(
    gw_cfg: dict,
    *,
    gateway_image: str,
    ledger_dir: Path,
    tickets_dir: Path,
    secret_env: dict,
    port: int = 18300,
    receipt_key_hex: str | None = None,
    allow_synthetic_ids: bool = False,
    stats_sidecar_url: str | None = None,
    stats_sidecar_auth: str | None = None,
):
    from quantevo.p04 import ROOT, save
    from quantevo.p04c.runner_c import HostGatewayHandleC
    from . import LAB

    for mid in gw_cfg.get("allowed_models") or []:
        if mid in BANNED_V32_IDS:
            raise PermissionError(f"P05-C Section 2.4 forbids DeepSeek-V3.2: {mid}")

    ledger_dir.mkdir(parents=True, exist_ok=True)
    tickets_dir.mkdir(parents=True, exist_ok=True)
    gw_name = f"qe-p05c-gw-{port}"
    subprocess.run(["docker", "rm", "-f", gw_name], capture_output=True)
    cfg_path = LAB / f"gateway_p05c_{port}.json"
    save(cfg_path, gw_cfg)
    rkey = receipt_key_hex or secrets.token_hex(32)
    env = dict(
        os.environ,
        **secret_env,
        QE_RECEIPT_KEY_HEX=rkey,
        QE_STATS_SIDECAR_URL=stats_sidecar_url or "",
        QE_STATS_SIDECAR_AUTH=stats_sidecar_auth or "",
    )
    cmd = [
        "docker", "run", "-d", "--rm", "--name", gw_name,
        "--add-host", "host.docker.internal:host-gateway",
        "--memory", "384m", "--cpus", "1",
        "-p", f"127.0.0.1:{port}:8080",
        "-e", "LLM_API_KEY", "-e", "LLM_BASE_URL", "-e", "QE_RECEIPT_KEY_HEX",
        "-e", "QE_STATS_SIDECAR_URL", "-e", "QE_STATS_SIDECAR_AUTH",
        "-e", "QE_P05C_GW_CFG=/config/gateway.json",
        "-e", "QE_P05C_LEDGER=/ledger",
        "-e", "QE_P05C_TICKETS=/tickets",
        "-e", f"QE_ALLOW_SYNTH_IDS={'1' if allow_synthetic_ids else '0'}",
        "-v", f"{ROOT / 'quantevo'}:/app/quantevo:ro",
        "-v", f"{tickets_dir}:/tickets:ro",
        "-v", f"{cfg_path}:/config/gateway.json:ro",
        "-v", f"{ledger_dir}:/ledger",
        gateway_image,
        "python", "-c",
        (
            "import json, os, sys; from pathlib import Path; sys.path.insert(0, '/app'); "
            "from http.server import ThreadingHTTPServer; "
            "from quantevo.p05c.gateway_c5 import GatewayRuntimeC5, make_handler_c5; "
            "cfg = json.loads(Path(os.environ['QE_P05C_GW_CFG']).read_text()); "
            "rt = GatewayRuntimeC5(upstream_url=os.environ['LLM_BASE_URL'], api_key=os.environ['LLM_API_KEY'], "
            "ledger_dir=Path(os.environ['QE_P05C_LEDGER']), tickets_dir=Path(os.environ['QE_P05C_TICKETS']), "
            "cfg=cfg, stage_cap_cny=float(cfg['stage_cap_cny']), "
            "receipt_secret_key=bytes.fromhex(os.environ['QE_RECEIPT_KEY_HEX']), "
            "allow_synthetic_ids=os.environ.get('QE_ALLOW_SYNTH_IDS','0')=='1', "
            "stats_sidecar_url=os.environ.get('QE_STATS_SIDECAR_URL') or None, "
            "stats_sidecar_auth=os.environ.get('QE_STATS_SIDECAR_AUTH') or None); "
            "srv = ThreadingHTTPServer(('0.0.0.0', 8080), make_handler_c5(rt)); "
            "print('p05c gateway ready model=' + cfg['allowed_models'][0] + ' cap=' + str(cfg['stage_cap_cny']), flush=True); "
            "srv.serve_forever()"
        ),
    ]
    subprocess.check_output(cmd, env=env, text=True)
    time.sleep(2.0)
    print(subprocess.check_output(["docker", "logs", gw_name], text=True).strip(), flush=True)
    return gw_name, HostGatewayHandleC(f"http://127.0.0.1:{port}", ledger_dir, tickets_dir)
