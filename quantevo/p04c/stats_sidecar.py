"""Host-side Trusted Statistics Sidecar HTTP Server (Track A / T02).

Holds the ephemeral HMAC-SHA256 signing key and runs submitted `factor.py` strictly inside
isolated Docker `worker_p04` (`--network none --read-only`, zero credentials/keys).
Only the P04-c gateway container relays authenticated `/_stats/evaluate` requests to this
host sidecar; untrusted Pi containers never see the signing key or host Docker socket.
"""
from __future__ import annotations

import base64
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .receipts import TrustedStatsService


def start_stats_sidecar(
    svc: TrustedStatsService,
    *,
    internal_auth_token: str,
    host: str = "0.0.0.0",
    port: int = 18099,
) -> tuple[ThreadingHTTPServer, int]:
    class StatsHandler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def _send(self, code: int, obj: dict) -> None:
            data = json.dumps(obj, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_POST(self):
            if self.path.rstrip("/") != "/evaluate":
                return self._send(404, {"error": "not found"})
            if self.headers.get("X-QE-Stats-Auth") != internal_auth_token:
                return self._send(403, {"error": "unauthorized"})
            n = int(self.headers.get("Content-Length", "0"))
            try:
                req = json.loads(self.rfile.read(n).decode("utf-8"))
                code_bytes = base64.b64decode(req["code_b64"])
                receipt = svc.evaluate_and_sign(
                    code_bytes=code_bytes,
                    experiment_id=str(req["experiment_id"]),
                    run_id=str(req["run_id"]),
                    task_id=str(req["task_id"]),
                    horizon=int(req.get("horizon") or 5),
                    nw_lags=int(req.get("nw_lags") or 10),
                )
            except ValueError as exc:
                return self._send(429, {"error": str(exc)})
            except Exception as exc:
                return self._send(400, {"error": f"{type(exc).__name__}: {exc}"})
            return self._send(200, receipt)

    srv = ThreadingHTTPServer((host, port), StatsHandler)
    actual_port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    return srv, actual_port
