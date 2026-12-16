"""P04-d Gateway Runtime upgrading P04-c Gateway with Egress V2 & independent `p04d.db` ledger.

Reuses `quantevo.p04c.gateway_c` (BookV3 + `/_stats/evaluate` relay + SQLite atomic budget)
without modifying any P04-c file:
- Scans ALL top-level request fields (`user`, `metadata`, `tools`, `extra_body`, etc.)
- Upgrades message projection to convert non-receipt `OK:`/`FAIL:` bash lines into closed JSON codes
- Persists strictly to `.lab/p04d/ledger/p04d.db`
"""
from __future__ import annotations

import io
import json
import os
import secrets
import subprocess
import time
from pathlib import Path

from quantevo.p04c import gateway_c as _gw_c
from quantevo.p04c.budget import BookV3
from quantevo.p04c.gateway_c import GatewayRuntimeC, make_handler_c
from quantevo.p04c.receipts import enforce_egress_boundary as _orig_egress

from .egress_v2 import _scan_any_json_value, _structured_non_receipt_feedback


def _egress_v2_messages(
    messages: list[dict],
    *,
    receipt_secret_key: bytes | None,
    run_id: str,
    task_id: str,
    allow_synthetic_ids: bool = True,
    now: float | None = None,
    seen_nonces: dict | None = None,
) -> tuple[list[dict], dict]:
    proj, audit = _orig_egress(
        messages,
        receipt_secret_key=receipt_secret_key,
        run_id=run_id,
        task_id=task_id,
        allow_synthetic_ids=allow_synthetic_ids,
        now=now,
        seen_nonces=seen_nonces,
    )
    converted = 0
    for msg in proj:
        if msg.get("role") == "tool":
            c = str(msg.get("content") or "")
            if c.startswith("OK:") or c.startswith("FAIL:"):
                msg["content"] = _structured_non_receipt_feedback(c)
                converted += 1
    return proj, {**audit, "egress_version": "p04d-egress-v2", "structured_feedback_converted": converted}


class GatewayRuntimeD(GatewayRuntimeC):
    """Subclass using isolated `p04d.db` ledger without modifying P04-c."""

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
            self.ledger_dir / "p04d.db",
            self.cfg["strict"],
            stage_cap_cny=float(self.cfg["stage_cap_cny"]),
            price_input=prices["input"],
            price_output=prices["output"],
            cooldown_threshold=self.cfg.get("cooldown_threshold", 3),
            cooldown_window_s=self.cfg.get("cooldown_window_s", 120.0),
            cooldown_duration_s=self.cfg.get("cooldown_duration_s", 10.0),
        )
        self.book.recover_after_restart()


def make_handler_d(rt: GatewayRuntimeD):
    """HTTP handler enforcing Egress V2 (all top-level fields + closed structured non-receipt feedback)."""
    # Upgrade gateway_c's message projector in-process (zero double-projection!)
    _gw_c.enforce_egress_boundary = _egress_v2_messages
    BaseHandler = make_handler_c(rt)

    class P04dHandler(BaseHandler):
        def do_POST(self):
            path = self.path[3:] if self.path.startswith("/v1") else self.path
            if path != "/chat/completions":
                return super().do_POST()

            n = int(self.headers.get("Content-Length", "0"))
            auth = self.headers.get("Authorization", "")
            scope = rt.lookup_grant(auth)
            if not (0 < n < 2_500_000) or scope is None:
                return self._send(403, {"error": {"message": "unauthorized or invalid length"}})

            raw_body = self.rfile.read(n)
            if scope.get("role", "research") == "research":
                try:
                    req_obj = json.loads(raw_body.decode("utf-8"))
                except Exception:
                    return self._send(400, {"error": {"message": "invalid_json_body"}})
                if isinstance(req_obj, dict):
                    for k, v in req_obj.items():
                        if k == "messages":
                            continue
                        viol = _scan_any_json_value(v, k, allow_synthetic_ids=rt.allow_synthetic_ids)
                        if viol:
                            rt.record(
                                str(scope["run"]),
                                {
                                    "ts": time.time(),
                                    "run": scope["run"],
                                    "task": scope["task"],
                                    "block": scope.get("block", "default"),
                                    "model": str(req_obj.get("model", "")),
                                    "status": 400,
                                    "refused_reason": viol,
                                    "fault_type": "none",
                                    "cost_cny": 0.0,
                                    "total_tokens": 0,
                                },
                                b"{}",
                                b"",
                            )
                            return self._send(400, {"error": {"message": f"QuantEvo egress v2: {viol}"}})

            self.headers.replace_header("Content-Length", str(len(raw_body)))
            self.rfile = io.BytesIO(raw_body)
            return super().do_POST()

    return P04dHandler


def start_docker_gateway_d(
    gw_cfg: dict,
    *,
    gateway_image: str,
    ledger_dir: Path,
    tickets_dir: Path,
    secret_env: dict,
    port: int = 18100,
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
    gw_name = f"qe-p04d-gw-{port}"
    subprocess.run(["docker", "rm", "-f", gw_name], capture_output=True)
    cfg_path = LAB / f"gateway_p04d_{port}.json"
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
        "-e", "QE_P04D_GW_CFG=/config/gateway.json",
        "-e", "QE_P04D_LEDGER=/ledger",
        "-e", "QE_P04D_TICKETS=/tickets",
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
            "from quantevo.p04d.gateway_d import GatewayRuntimeD, make_handler_d; "
            "cfg = json.loads(Path(os.environ['QE_P04D_GW_CFG']).read_text()); "
            "rt = GatewayRuntimeD(upstream_url=os.environ['LLM_BASE_URL'], api_key=os.environ['LLM_API_KEY'], "
            "ledger_dir=Path(os.environ['QE_P04D_LEDGER']), tickets_dir=Path(os.environ['QE_P04D_TICKETS']), "
            "cfg=cfg, stage_cap_cny=float(cfg['stage_cap_cny']), "
            "receipt_secret_key=bytes.fromhex(os.environ['QE_RECEIPT_KEY_HEX']), "
            "allow_synthetic_ids=os.environ.get('QE_ALLOW_SYNTH_IDS','0')=='1', "
            "stats_sidecar_url=os.environ.get('QE_STATS_SIDECAR_URL') or None, "
            "stats_sidecar_auth=os.environ.get('QE_STATS_SIDECAR_AUTH') or None); "
            "srv = ThreadingHTTPServer(('0.0.0.0', 8080), make_handler_d(rt)); "
            "print('p04d gateway ready model=' + cfg['allowed_models'][0] + ' cap=' + str(cfg['stage_cap_cny']), flush=True); "
            "srv.serve_forever()"
        ),
    ]
    subprocess.check_output(cmd, env=env, text=True)
    time.sleep(2.0)
    print(subprocess.check_output(["docker", "logs", gw_name], text=True).strip(), flush=True)
    return gw_name, HostGatewayHandleC(f"http://127.0.0.1:{port}", ledger_dir, tickets_dir)
