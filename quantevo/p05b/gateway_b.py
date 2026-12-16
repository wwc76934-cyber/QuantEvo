"""P05-B Pi-Compatible Gateway V3 (`quantevo.p05b.gateway_b`).

100% stdlib-only at import time so it executes cleanly inside the minimal gateway Docker image.
Upgrades `GatewayRuntimeC` without modifying any P04-c / P04-d / P05-A file:
- Uses isolated P05-B SQLite budget ledger (`p05b.db`, hard cap 50.00 CNY).
- Enforces Pi-compatible Egress V3 (`enforce_egress_boundary_v3`):
  * Allowlists Pi's exact tool names (`bash`, `read`, `write`, `edit`) and top-level fields.
  * Scans ALL request fields and `assistant.tool_calls[].function.arguments` without wiping
    valid tool arguments, restoring real multi-turn Pi coding & debugging.
  * Cryptographically verifies HMAC-SHA256 receipts from `TrustedResearchServiceB`.
- Relays `/_stats/evaluate`, `/_stats/backtest`, and `/_stats/kb_query` to the host sidecar
  so untrusted Pi containers NEVER mount raw real financial data or hold worker/signing keys.
"""
from __future__ import annotations

import io
import json
import os
import secrets
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path

from quantevo.p04c import gateway_c as _gw_c
from quantevo.p04c.budget import BookV3
from quantevo.p04c.gateway_c import GatewayRuntimeC, make_handler_c

from .egress_b import enforce_egress_boundary_v3, validate_pi_request_shape


def _egress_v3_messages(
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
    body, audit = enforce_egress_boundary_v3(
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


class GatewayRuntimeB(GatewayRuntimeC):
    """Isolated P05-B Gateway runtime backed strictly by `.lab/p05b/ledger/p05b.db`."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        p04c_tmp = self.ledger_dir / "p04c.db"
        if p04c_tmp.is_file() and p04c_tmp.stat().st_size <= 32768:
            try:
                p04c_tmp.unlink()
            except OSError:
                pass
        model_id = self.cfg["allowed_models"][0]
        prices = self.cfg["prices_cny_per_mtok"][model_id]
        self.book = BookV3(
            self.ledger_dir / "p05b.db",
            self.cfg["strict"],
            stage_cap_cny=float(self.cfg["stage_cap_cny"]),
            price_input=prices["input"],
            price_output=prices["output"],
            cooldown_threshold=self.cfg.get("cooldown_threshold", 3),
            cooldown_window_s=self.cfg.get("cooldown_window_s", 120.0),
            cooldown_duration_s=self.cfg.get("cooldown_duration_s", 10.0),
        )
        self.book.recover_after_restart()


def make_handler_b(rt: GatewayRuntimeB):
    """HTTP handler enforcing Pi-compatible Egress V3 + rich trusted research sidecar relays."""
    _gw_c.enforce_egress_boundary = _egress_v3_messages
    BaseHandler = make_handler_c(rt)

    class P05bHandler(BaseHandler):
        def _relay_sidecar(self, endpoint: str, scope: dict, raw_body: bytes, timeout_s: int = 120):
            if not rt.stats_sidecar_url or not rt.stats_sidecar_auth:
                return self._send(503, {"error": "research sidecar not configured"})
            try:
                req_obj = json.loads(raw_body.decode("utf-8"))
                req_obj["run_id"] = scope["run"]
                req_obj["task_id"] = scope["task"]
                fwd = json.dumps(req_obj, ensure_ascii=False).encode("utf-8")
                sreq = urllib.request.Request(
                    rt.stats_sidecar_url + endpoint,
                    data=fwd,
                    method="POST",
                    headers={
                        "Content-Type": "application/json",
                        "X-QE-Stats-Auth": rt.stats_sidecar_auth,
                    },
                )
                with urllib.request.urlopen(sreq, timeout=timeout_s) as sresp:
                    raw_s = sresp.read()
                    self.send_response(sresp.status)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(raw_s)))
                    self.end_headers()
                    self.wfile.write(raw_s)
                    return
            except urllib.error.HTTPError as exc:
                return self._send(exc.code, {"error": exc.read().decode("utf-8", errors="replace")[:400]})
            except Exception as exc:
                return self._send(502, {"error": f"sidecar relay error: {type(exc).__name__}: {exc}"})

        def do_POST(self):
            path = self.path[3:] if self.path.startswith("/v1") else self.path
            n = int(self.headers.get("Content-Length", "0"))
            auth = self.headers.get("Authorization", "")
            scope = rt.lookup_grant(auth)
            if not (0 < n < 2_500_000) or scope is None:
                return self._send(403, {"error": {"message": "unauthorized or invalid length"}})

            raw_body = self.rfile.read(n)
            if path in ("/_stats/evaluate", "/_stats/backtest", "/_stats/kb_query"):
                ep = path[len("/_stats"):]
                return self._relay_sidecar(ep, scope, raw_body, timeout_s=150 if ep == "/backtest" else 90)

            if path == "/chat/completions" and scope.get("role", "research") == "research":
                try:
                    req_obj = json.loads(raw_body.decode("utf-8"))
                    validate_pi_request_shape(req_obj, allow_synthetic_ids=rt.allow_synthetic_ids)
                except ValueError as exc:
                    rt.record(
                        str(scope["run"]),
                        {
                            "ts": time.time(),
                            "run": scope["run"],
                            "task": scope["task"],
                            "block": scope.get("block", "default"),
                            "model": str((req_obj if isinstance(req_obj, dict) else {}).get("model", "")),
                            "status": 400,
                            "refused_reason": str(exc),
                            "fault_type": "none",
                            "cost_cny": 0.0,
                            "total_tokens": 0,
                        },
                        b"{}",
                        b"",
                    )
                    return self._send(400, {"error": {"message": f"QuantEvo P05-B egress v3: {exc}"}})
                except Exception:
                    return self._send(400, {"error": {"message": "invalid_json_body"}})

            self.headers.replace_header("Content-Length", str(len(raw_body)))
            self.rfile = io.BytesIO(raw_body)
            return super().do_POST()

    return P05bHandler


def start_docker_gateway_b(
    gw_cfg: dict,
    *,
    gateway_image: str,
    ledger_dir: Path,
    tickets_dir: Path,
    secret_env: dict,
    port: int = 18200,
    receipt_key_hex: str | None = None,
    allow_synthetic_ids: bool = False,
    stats_sidecar_url: str | None = None,
    stats_sidecar_auth: str | None = None,
):
    from quantevo.p04 import ROOT, save
    from quantevo.p04c.runner_c import HostGatewayHandleC
    from . import LAB

    ledger_dir.mkdir(parents=True, exist_ok=True)
    tickets_dir.mkdir(parents=True, exist_ok=True)
    gw_name = f"qe-p05b-gw-{port}"
    subprocess.run(["docker", "rm", "-f", gw_name], capture_output=True)
    cfg_path = LAB / f"gateway_p05b_{port}.json"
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
        "-e", "QE_P05B_GW_CFG=/config/gateway.json",
        "-e", "QE_P05B_LEDGER=/ledger",
        "-e", "QE_P05B_TICKETS=/tickets",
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
            "from quantevo.p05b.gateway_b import GatewayRuntimeB, make_handler_b; "
            "cfg = json.loads(Path(os.environ['QE_P05B_GW_CFG']).read_text()); "
            "rt = GatewayRuntimeB(upstream_url=os.environ['LLM_BASE_URL'], api_key=os.environ['LLM_API_KEY'], "
            "ledger_dir=Path(os.environ['QE_P05B_LEDGER']), tickets_dir=Path(os.environ['QE_P05B_TICKETS']), "
            "cfg=cfg, stage_cap_cny=float(cfg['stage_cap_cny']), "
            "receipt_secret_key=bytes.fromhex(os.environ['QE_RECEIPT_KEY_HEX']), "
            "allow_synthetic_ids=os.environ.get('QE_ALLOW_SYNTH_IDS','0')=='1', "
            "stats_sidecar_url=os.environ.get('QE_STATS_SIDECAR_URL') or None, "
            "stats_sidecar_auth=os.environ.get('QE_STATS_SIDECAR_AUTH') or None); "
            "srv = ThreadingHTTPServer(('0.0.0.0', 8080), make_handler_b(rt)); "
            "print('p05b gateway ready model=' + cfg['allowed_models'][0] + ' cap=' + str(cfg['stage_cap_cny']), flush=True); "
            "srv.serve_forever()"
        ),
    ]
    subprocess.check_output(cmd, env=env, text=True)
    time.sleep(2.0)
    print(subprocess.check_output(["docker", "logs", gw_name], text=True).strip(), flush=True)
    return gw_name, HostGatewayHandleC(f"http://127.0.0.1:{port}", ledger_dir, tickets_dir)
