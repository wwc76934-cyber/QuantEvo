"""P04-c Gateway combining BookV3 per-request reservation + All-Message Signed-Receipt Egress Guard.

Key guarantees:
- One priced model per gateway instance (strict accounting).
- Research role (`role == "research"`) passes ALL messages through `enforce_egress_boundary`:
  blocks raw security identifiers / price rows / secrets in user, system, assistant, tool, and tool_calls;
  admits rich aggregate statistics ONLY when cryptographically signed by `TrustedStatsService` for the active run/task.
- Untrusted research workers NEVER receive gateway tokens or HMAC signing keys.
"""
from __future__ import annotations

import hashlib
import json
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .budget import BookV3
from .receipts import enforce_egress_boundary


def _extract_retry_after(headers) -> float | None:
    if not headers:
        return None
    val = headers.get("Retry-After")
    if not val:
        return None
    try:
        return float(val)
    except ValueError:
        return None


class GatewayRuntimeC:
    def __init__(
        self,
        *,
        upstream_url: str,
        api_key: str,
        ledger_dir: Path,
        tickets_dir: Path,
        cfg: dict,
        stage_cap_cny: float,
        receipt_secret_key: bytes | None = None,
        allow_synthetic_ids: bool = True,
        stats_sidecar_url: str | None = None,
        stats_sidecar_auth: str | None = None,
    ):
        self.upstream_url = upstream_url.rstrip("/")
        self.api_key = api_key
        self.ledger_dir = Path(ledger_dir)
        self.tickets_dir = Path(tickets_dir)
        self.ledger_dir.mkdir(parents=True, exist_ok=True)
        self.tickets_dir.mkdir(parents=True, exist_ok=True)
        self.cfg = cfg
        self.receipt_secret_key = receipt_secret_key
        self.allow_synthetic_ids = bool(allow_synthetic_ids)
        self.stats_sidecar_url = stats_sidecar_url.rstrip("/") if stats_sidecar_url else None
        self.stats_sidecar_auth = stats_sidecar_auth
        self.lock = threading.Lock()
        self.seen_nonces: dict[str, tuple[str, str, str | None]] = {}
        self.ledger_jsonl = self.ledger_dir / "ledger.jsonl"
        if len(cfg["allowed_models"]) != 1:
            raise ValueError("One priced model per gateway instance")
        model_id = cfg["allowed_models"][0]
        prices = cfg["prices_cny_per_mtok"][model_id]
        self.book = BookV3(
            self.ledger_dir / "p04c.db",
            cfg["strict"],
            stage_cap_cny=stage_cap_cny,
            price_input=prices["input"],
            price_output=prices["output"],
            cooldown_threshold=cfg.get("cooldown_threshold", 3),
            cooldown_window_s=cfg.get("cooldown_window_s", 120.0),
            cooldown_duration_s=cfg.get("cooldown_duration_s", 10.0),
        )
        self.book.recover_after_restart()
        self.max_transient_retries = int(cfg.get("max_transient_retries", 2))
        self.retry_backoff_s = float(cfg.get("retry_backoff_s", 1.5))

    def issue_grant(self, token: str, *, run: str, task: str, block: str, deadline: float, role: str = "research") -> Path:
        h = hashlib.sha256(f"Bearer {token}".encode()).hexdigest()
        p = self.tickets_dir / h
        p.write_text(
            json.dumps({"run": run, "task": task, "block": block, "deadline": deadline, "role": role}),
            encoding="utf-8",
        )
        return p

    def revoke_grant(self, token: str) -> None:
        h = hashlib.sha256(f"Bearer {token}".encode()).hexdigest()
        (self.tickets_dir / h).unlink(missing_ok=True)

    def lookup_grant(self, auth_header: str) -> dict | None:
        h = hashlib.sha256(auth_header.encode()).hexdigest()
        p = self.tickets_dir / h
        if not p.is_file():
            return None
        return json.loads(p.read_text(encoding="utf-8"))

    def record(self, run: str, rec: dict, req_body: bytes, resp_body: bytes) -> None:
        with self.lock:
            d = self.ledger_dir / "bodies" / run
            d.mkdir(parents=True, exist_ok=True)
            seq = len(list(d.glob("*.req.json"))) + 1
            rec["seq"] = seq
            stem = f"{seq:05d}"
            (d / f"{stem}.req.json").write_bytes(req_body)
            (d / f"{stem}.resp.txt").write_bytes(resp_body)
            with self.ledger_jsonl.open("a", encoding="utf-8") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def make_handler_c(rt: GatewayRuntimeC):
    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def end_headers(self):
            self.send_header("Connection", "close")
            super().end_headers()

        def log_message(self, *args):
            pass

        def _send(self, code: int, obj: dict) -> None:
            data = json.dumps(obj, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            if self.path.rstrip("/") == "/_health":
                return self._send(200, {"ok": True, **rt.book.summary()})
            return self._send(404, {})

        def do_POST(self):
            self.close_connection = True
            n = int(self.headers.get("Content-Length", "0"))
            auth = self.headers.get("Authorization", "")
            scope = rt.lookup_grant(auth)
            if not (0 < n < 2_500_000) or scope is None:
                return self._send(403, {"error": {"message": "unauthorized or invalid length"}})

            run = scope["run"]
            task = scope["task"]
            block = scope.get("block", "default")
            role = scope.get("role", "research")
            deadline = float(scope["deadline"])
            body = self.rfile.read(n)

            path = self.path[3:] if self.path.startswith("/v1") else self.path
            if path == "/_stats/evaluate":
                if not rt.stats_sidecar_url or not rt.stats_sidecar_auth:
                    return self._send(503, {"error": "stats sidecar not configured"})
                try:
                    req_obj = json.loads(body)
                    fwd_stats = json.dumps(
                        {
                            "experiment_id": str(req_obj.get("experiment_id") or "exp-000"),
                            "code_b64": str(req_obj["code_b64"]),
                            "run_id": run,
                            "task_id": task,
                            "horizon": int(req_obj.get("horizon") or 5),
                            "nw_lags": int(req_obj.get("nw_lags") or 10),
                        }
                    ).encode("utf-8")
                    sreq = urllib.request.Request(
                        rt.stats_sidecar_url + "/evaluate",
                        data=fwd_stats,
                        method="POST",
                        headers={
                            "Content-Type": "application/json",
                            "X-QE-Stats-Auth": rt.stats_sidecar_auth,
                        },
                    )
                    with urllib.request.urlopen(sreq, timeout=70) as sresp:
                        raw_s = sresp.read()
                        self.send_response(sresp.status)
                        self.send_header("Content-Type", "application/json")
                        self.send_header("Content-Length", str(len(raw_s)))
                        self.end_headers()
                        self.wfile.write(raw_s)
                        return
                except urllib.error.HTTPError as exc:
                    return self._send(exc.code, {"error": exc.read().decode("utf-8", errors="replace")[:300]})
                except Exception as exc:
                    return self._send(502, {"error": f"stats relay error: {type(exc).__name__}"})

            if path != "/chat/completions":
                return self._send(404, {"error": {"message": f"path {path} not allowed"}})
            try:
                req = json.loads(body)
            except Exception:
                return self._send(400, {"error": {"message": "invalid json"}})
            if not isinstance(req, dict):
                return self._send(400, {"error": {"message": "body must be object"}})

            allowed = rt.cfg["allowed_models"]
            model = rt.cfg.get("model_aliases", {}).get(req.get("model", ""), req.get("model", ""))
            if model not in allowed:
                return self._send(400, {"error": {"message": f"model {model} not allowed"}})

            strict = rt.cfg["strict"]
            keep = ("messages", "model", "tools", "tool_choice", "stream", "response_format")
            clean_req = {k: v for k, v in req.items() if k in keep}

            # Enforce all-message egress boundary on research sessions!
            egress_audit = None
            if role == "research":
                try:
                    with rt.lock:
                        proj_msgs, egress_audit = enforce_egress_boundary(
                            clean_req.get("messages") or [],
                            receipt_secret_key=rt.receipt_secret_key,
                            run_id=run,
                            task_id=task,
                            allow_synthetic_ids=rt.allow_synthetic_ids,
                            seen_nonces=rt.seen_nonces,
                        )
                    clean_req["messages"] = proj_msgs
                except ValueError as exc:
                    rt.record(
                        run,
                        {
                            "ts": time.time(),
                            "run": run,
                            "task": task,
                            "block": block,
                            "model": model,
                            "status": 400,
                            "refused_reason": str(exc),
                            "fault_type": "none",
                            "cost_cny": 0.0,
                            "total_tokens": 0,
                        },
                        b"{}",
                        b"",
                    )
                    return self._send(400, {"error": {"message": f"QuantEvo egress guard: {exc}"}})

            clean_req["model"] = model
            clean_req["n"] = 1
            clean_req["temperature"] = float(rt.cfg.get("temperature", 0.5))
            if "enable_thinking" in rt.cfg:
                clean_req["enable_thinking"] = rt.cfg["enable_thinking"]
            req_max = int(req.get("max_tokens") or strict["visible_output_cap"])
            clean_req["max_tokens"] = min(req_max, int(strict["visible_output_cap"]))
            if strict.get("thinking_budget"):
                clean_req["thinking_budget"] = int(strict["thinking_budget"])
            stream = bool(clean_req.get("stream"))
            if stream:
                clean_req["stream_options"] = {"include_usage": True}
            fwd = json.dumps(clean_req, ensure_ascii=False).encode("utf-8")

            idem_key = self.headers.get("X-Idempotency-Key") or None
            attempt = 0
            while True:
                attempt += 1
                attempt_key = f"{idem_key}:a{attempt}" if (idem_key and attempt > 1) else idem_key
                try:
                    ticket, res_breakdown = rt.book.reserve_for_request(
                        run=run,
                        task=task,
                        block=block,
                        model=model,
                        deadline=deadline,
                        req=clean_req,
                        idempotency_key=attempt_key,
                    )
                except ValueError as exc:
                    msg = str(exc)
                    if msg.startswith("transient_cooldown:") and attempt <= rt.max_transient_retries + 1:
                        wait_s = min(rt.retry_backoff_s * attempt, 5.0)
                        if time.time() + wait_s < deadline:
                            time.sleep(wait_s)
                            continue
                    code = (
                        400
                        if msg.startswith("context_cap_exceeded:")
                        else 429
                        if msg.startswith("transient_cooldown:")
                        else 409
                        if msg.startswith("duplicate_request:")
                        else 403
                    )
                    rt.record(
                        run,
                        {
                            "ts": time.time(),
                            "run": run,
                            "task": task,
                            "block": block,
                            "model": model,
                            "status": code,
                            "refused_reason": msg,
                            "fault_type": "global_budget_exhausted" if msg == "global_budget_exhausted" else "none",
                            "cost_cny": 0.0,
                            "total_tokens": 0,
                        },
                        fwd,
                        b"",
                    )
                    return self._send(code, {"error": {"message": f"QuantEvo gateway: {msg}"}})

                t0 = time.time()
                usage: dict = {}
                status = 0
                chunks: list[bytes] = []
                exc_name = ""
                sent_to_upstream = True
                headers_received = False
                retry_after_s = None
                client_stream_started = False

                up = urllib.request.Request(
                    rt.upstream_url + path,
                    data=fwd,
                    method="POST",
                    headers={"Authorization": f"Bearer {rt.api_key}", "Content-Type": "application/json"},
                )
                try:
                    resp = urllib.request.urlopen(up, timeout=rt.cfg.get("upstream_timeout_s", 110))
                    status = resp.status
                    headers_received = True
                    resp_ctype = (resp.headers.get("Content-Type") or "").lower()
                    if stream and "event-stream" in resp_ctype:
                        client_stream_started = True
                        self.send_response(status)
                        self.send_header("Content-Type", resp.headers.get("Content-Type", "text/event-stream"))
                        self.send_header("Transfer-Encoding", "chunked")
                        self.end_headers()
                        for line in resp:
                            chunks.append(line)
                            if line.startswith(b"data:") and b"usage" in line:
                                try:
                                    u = json.loads(line[5:].strip()).get("usage")
                                    if u:
                                        usage = u
                                except Exception:
                                    pass
                            if line.strip() == b"data: [DONE]":
                                continue
                            self.wfile.write(f"{len(line):X}\r\n".encode() + line + b"\r\n")
                            self.wfile.flush()
                    else:
                        data = resp.read()
                        chunks.append(data)
                        try:
                            usage = json.loads(data).get("usage") or {}
                        except Exception:
                            usage = {}
                except urllib.error.HTTPError as e:
                    status = e.code
                    retry_after_s = _extract_retry_after(e.headers)
                    chunks.append(e.read())
                except urllib.error.URLError as e:
                    status = 599
                    reason = e.reason
                    exc_name = type(reason).__name__ + ":" + str(reason)
                    if isinstance(reason, ConnectionRefusedError):
                        sent_to_upstream = False
                    chunks.append(repr(e).encode("utf-8"))
                except Exception as e:
                    status = 599
                    exc_name = type(e).__name__ + ":" + str(e)
                    chunks.append(repr(e).encode("utf-8"))

                settled = rt.book.settle(
                    ticket,
                    status,
                    usage,
                    exc_name=exc_name,
                    sent_to_upstream=sent_to_upstream,
                    headers_received=headers_received,
                    retry_after_s=retry_after_s,
                )
                rec = {
                    "ts": t0,
                    "run": run,
                    "task": task,
                    "block": block,
                    "model": model,
                    "role": role,
                    "stream": stream,
                    "attempt": attempt,
                    "ticket": ticket,
                    "status": status,
                    "latency_s": round(time.time() - t0, 3),
                    "prompt_tokens": usage.get("prompt_tokens", 0),
                    "completion_tokens": usage.get("completion_tokens", 0),
                    "total_tokens": usage.get("total_tokens", 0),
                    "reserved_input_upper": res_breakdown["upper_tokens"],
                    "reserved_output_upper": res_breakdown["output_upper_tokens"],
                    "reserved_cost_cny": res_breakdown["cost_cny"],
                    "reservation_bound_violated": settled["reservation_bound_violated"],
                    "book_state": settled["state"],
                    "fault_type": settled["fault_type"],
                    "cost_cny": settled["cost_cny"],
                    "reserved_or_used_tokens": settled["tokens"],
                    "egress_audit": egress_audit,
                }
                raw_resp = b"".join(chunks)
                rt.record(run, rec, fwd, raw_resp)

                retryable = (
                    not client_stream_started
                    and settled["state"] in ("rate_limited", "transient_error", "conn_error_unbilled")
                    and attempt <= rt.max_transient_retries
                    and time.time() + rt.retry_backoff_s < deadline
                )
                if retryable:
                    sleep_s = min(retry_after_s or (rt.retry_backoff_s * attempt), 4.0)
                    time.sleep(sleep_s)
                    continue

                if client_stream_started:
                    if status == 200:
                        self.wfile.write(b"e\r\ndata: [DONE]\n\n\r\n0\r\n\r\n")
                        self.wfile.flush()
                    return
                if status == 200:
                    self.send_response(200)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(raw_resp)))
                    self.end_headers()
                    self.wfile.write(raw_resp)
                    return
                if status in (401, 402, 403, 429, 500, 502, 503, 504):
                    self.send_response(status)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(raw_resp)))
                    self.end_headers()
                    self.wfile.write(raw_resp)
                    return
                return self._send(
                    502,
                    {"error": {"message": f"upstream fault ({settled['fault_type']}): {exc_name}", "fault_type": settled["fault_type"]}},
                )

    return Handler


def start_gateway_c_thread(rt: GatewayRuntimeC, host: str = "127.0.0.1", port: int = 0) -> tuple[ThreadingHTTPServer, int]:
    srv = ThreadingHTTPServer((host, port), make_handler_c(rt))
    actual_port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    return srv, actual_port
