"""P04 fault-isolated OpenAI-compatible budget-gated gateway (Track A / T02).

Supports both:
- Containerized Pi research agents (grant files in `tickets_dir`, Bearer `qe-<token>`)
- Host-side NovaHarness Diagnosis & Proposer agents via `GatewayTransport` (same SQLite `BookV2`)
- Bounded retry ONLY on confirmed unbilled transient faults (`500/502/503/504`, `429`, pre-connect refusal)
- NEVER retries `uncertain` / timeout / mid-stream disconnect requests (prevents duplicate billing)
- NEVER bypasses provider caps, budget limits, or fatal 401/402/403 stops.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .gateway_book import BookV2, FATAL_GLOBAL_FAULTS


def minimize_pi_tools(messages):
    """Project Pi observations to fixed receipts. Never pass arbitrary stdout, tables or files."""
    result=[]
    calls={}
    for m in messages:
        if m.get("role")=="assistant":
            for call in m.get("tool_calls") or []:
                fn=call["function"]
                args=json.loads(fn["arguments"])
                calls[call["id"]]=(fn["name"],str(args.get("command","")))
        if m.get("role") in ("user","system","assistant"):
            result.append(m)
            continue
        if m.get("role")!="tool" or m.get("tool_call_id") not in calls:
            raise ValueError("unexpected tool envelope")
        tool,command=calls[m["tool_call_id"]]
        s=m.get("content")
        if isinstance(s,list):
            s="\n".join(x["text"] for x in s if x.get("type")=="text")
        text="Output withheld. Only aggregate /evaluate.py results and operation status are available."
        if tool in ("write","edit") and s.startswith("Successfully"):
            text="File operation succeeded."
        elif tool=="bash":
            errors=re.findall(r"\b(?:ValueError|NameError|IndexError|SyntaxError|KeyError|TypeError|AttributeError|FileNotFoundError|ModuleNotFoundError|ImportError|PermissionError|TimeoutError|RuntimeError|AssertionError|ZeroDivisionError|IndentationError)\b",s)
            if errors or "Command exited with code" in s:
                text="Command error: "+",".join(errors[:3])
            if re.search(r"\bpython3?\s+/evaluate[.]py\b",command):
                number=r"(-?\d{1,4}(?:[.]\d{1,22})?(?:e[+-]?\d{1,3})?)"
                pattern=(r"(?m)^\{'experiment_id': 'exp-\d{3}-[a-f0-9]{8}', 'days': (\d{1,3}), 'mean': "+
                         number+", 't10': "+number+", 'p': "+number+r"\}\s*$")
                hits=re.findall(pattern,s)
                if len(hits)==1:
                    days,mean,t,p=map(float,hits[0])
                    if 0<=days<=500 and abs(mean)<=1 and abs(t)<10000 and 0<=p<=1:
                        text=f"Evaluation summary days={int(days)}, mean={mean:.9g}, t10={t:.9g}, p={p:.9g}"
                        annual=re.search(r"annual mean IC \{'2022': "+number+", '2023': "+number+r"\}",s)
                        if annual and all(abs(float(x))<=1 for x in annual.groups()):
                            text+="; annual IC 2022/2023="+"/".join(f"{float(x):.6g}" for x in annual.groups())
            wall=re.search(r"\[harness\] wall clock: (\d{1,2}) of 10 minutes used",s)
            if wall:
                text+=" Wall minutes used: "+str(int(wall[1]))
        result.append(dict(role="tool",tool_call_id=m["tool_call_id"],content=text))
    return result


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


class GatewayRuntime:
    """Stateful runtime owned by a single P04 gateway server (testable in-process with mock upstream)."""

    def __init__(
        self,
        *,
        upstream_url: str,
        api_key: str,
        ledger_dir: Path,
        tickets_dir: Path,
        cfg: dict,
        stage_cap_cny: float,
    ):
        self.upstream_url = upstream_url.rstrip("/")
        self.api_key = api_key
        self.ledger_dir = Path(ledger_dir)
        self.tickets_dir = Path(tickets_dir)
        self.ledger_dir.mkdir(parents=True, exist_ok=True)
        self.tickets_dir.mkdir(parents=True, exist_ok=True)
        self.cfg = cfg
        self.lock = threading.Lock()
        self.ledger_jsonl = self.ledger_dir / "ledger.jsonl"
        if len(cfg["allowed_models"]) != 1:
            raise ValueError("One priced model per gateway")
        prices = cfg["prices_cny_per_mtok"].get(cfg["allowed_models"][0])
        if not prices and cfg.get("stage") == "P04b":
            raise ValueError("No registered price")
        prices = prices or cfg["prices_cny_per_mtok"]["default"]
        self.book = BookV2(
            self.ledger_dir / "p04.db",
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


def make_handler(rt: GatewayRuntime):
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
            deadline = float(scope["deadline"])
            body = self.rfile.read(n)

            path = self.path[3:] if self.path.startswith("/v1") else self.path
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
            if rt.cfg.get("stage")=="P04b" and scope.get("role")=="research":
                try:
                    clean_req["messages"]=minimize_pi_tools(clean_req["messages"])
                except (KeyError,TypeError,AttributeError,ValueError):
                    return self._send(400, {"error":{"message":"unrecognized Pi observation"}})
            clean_req["model"] = model
            clean_req["n"] = 1
            if "enable_thinking" in rt.cfg:
                clean_req["enable_thinking"] = rt.cfg["enable_thinking"]
            clean_req["temperature"] = float(rt.cfg.get("temperature", 0.5))
            req_max = int(req.get("max_tokens") or strict["output"])
            clean_req["max_tokens"] = min(req_max, int(strict.get("visible_output",strict["output"])))
            if strict.get("thinking_budget"):
                clean_req["thinking_budget"] = strict["thinking_budget"]
            stream = bool(clean_req.get("stream"))
            if stream:
                clean_req["stream_options"] = {"include_usage": True}
            fwd = json.dumps(clean_req).encode("utf-8")

            idem_key = self.headers.get("X-Idempotency-Key") or None
            attempt = 0
            while True:
                attempt += 1
                attempt_key = f"{idem_key}:a{attempt}" if (idem_key and attempt > 1) else idem_key
                try:
                    ticket = rt.book.reserve(run, task, deadline, block=block, idempotency_key=attempt_key)
                except ValueError as exc:
                    msg = str(exc)
                    if msg.startswith("transient_cooldown:") and attempt <= rt.max_transient_retries + 1:
                        wait_s = min(rt.retry_backoff_s * attempt, 5.0)
                        if time.time() + wait_s < deadline:
                            time.sleep(wait_s)
                            continue
                    code = 429 if msg.startswith("transient_cooldown:") else 409 if msg.startswith("duplicate_request:") else 403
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
                    "path": path,
                    "stream": stream,
                    "role": scope.get("role","research"),
                    "cached": (usage.get("prompt_tokens_details") or {}).get("cached_tokens"),
                    "reasoning": (usage.get("completion_tokens_details") or {}).get("reasoning_tokens"),
                    "attempt": attempt,
                    "ticket": ticket,
                    "status": status,
                    "latency_s": round(time.time() - t0, 3),
                    "prompt_tokens": usage.get("prompt_tokens", 0),
                    "completion_tokens": usage.get("completion_tokens", 0),
                    "total_tokens": usage.get("total_tokens", 0),
                    "usage_missing": not usage,
                    "book_state": settled["state"],
                    "fault_type": settled["fault_type"],
                    "cost_cny": settled["cost_cny"],
                    "reserved_or_used_tokens": settled["tokens"],
                }
                raw_resp = b"".join(chunks)
                rt.record(run, rec, fwd, raw_resp)

                # Retry ONLY confirmed unbilled transient faults when no response was started to client!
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
                    {
                        "error": {
                            "message": f"upstream fault ({settled['fault_type']}): {exc_name}",
                            "fault_type": settled["fault_type"],
                        }
                    },
                )

    return Handler


def start_gateway_thread(rt: GatewayRuntime, host: str = "127.0.0.1", port: int = 0) -> tuple[ThreadingHTTPServer, int]:
    srv = ThreadingHTTPServer((host, port), make_handler(rt))
    actual_port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    return srv, actual_port


class GatewayTransport:
    """NovaHarness `Agent`-compatible transport (`transport.call(model, system, prompt, call_dir, max_tokens, ...)`).

    Routes every Diagnosis / Proposer / Distiller call through QuantEvo's SQLite-budget-gated gateway,
    saving NovaHarness-compatible `output.txt` and `receipt.json` inside `call_dir`.
    Uses SSE streaming by default (falling back cleanly to JSON for mock servers) to avoid idle read
    timeouts on slow reasoning/JSON responses, and honors gateway 429 `transient_cooldown` sleeps
    without burning `Agent.ask` call slots.
    """

    def __init__(self, gateway_url: str, run_token: str, *, timeout_s: float = 120.0, stream: bool = True):
        self.gateway_url = gateway_url.rstrip("/")
        self.run_token = run_token
        self.timeout_s = float(timeout_s)
        self.stream = bool(stream)

    def call(
        self,
        model: str,
        system: str,
        prompt: str,
        call_dir: Path | str,
        max_tokens: int = 3072,
        *,
        response_format: dict | None = None,
    ) -> str:
        import re

        call_dir = Path(call_dir)
        call_dir.mkdir(parents=True, exist_ok=True)
        msgs = []
        if system:
            msgs.append({"role": "system", "content": system})
        msgs.append({"role": "user", "content": prompt})
        payload: dict = {"model": model, "messages": msgs, "max_tokens": int(max_tokens), "stream": self.stream}
        if response_format is not None:
            payload["response_format"] = response_format
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        (call_dir / "request.json").write_bytes(body)

        t0 = time.time()
        last_err = None
        for wait_try in range(6):
            idem = hashlib.sha256(f"{call_dir.resolve()}:{model}:{len(body)}:w{wait_try}".encode()).hexdigest()[:32]
            req = urllib.request.Request(
                f"{self.gateway_url}/v1/chat/completions",
                data=body,
                method="POST",
                headers={
                    "Authorization": f"Bearer {self.run_token}",
                    "Content-Type": "application/json",
                    "X-Idempotency-Key": idem,
                },
            )
            try:
                with urllib.request.urlopen(req, timeout=self.timeout_s) as resp:
                    ctype = (resp.headers.get("Content-Type") or "").lower()
                    if "text/event-stream" in ctype:
                        text_parts: list[str] = []
                        usage: dict = {}
                        finish_reason = None
                        for raw_line in resp:
                            line = raw_line.decode("utf-8", errors="replace").strip()
                            if not line.startswith("data:"):
                                continue
                            data_str = line[5:].strip()
                            if data_str == "[DONE]":
                                break
                            try:
                                chunk = json.loads(data_str)
                            except Exception:
                                continue
                            if chunk.get("usage"):
                                usage = chunk["usage"]
                            for ch in chunk.get("choices") or []:
                                delta = ch.get("delta") or {}
                                if delta.get("content"):
                                    text_parts.append(str(delta["content"]))
                                if ch.get("finish_reason"):
                                    finish_reason = ch["finish_reason"]
                        text = "".join(text_parts)
                    else:
                        raw = resp.read()
                        obj = json.loads(raw.decode("utf-8"))
                        choice = (obj.get("choices") or [{}])[0]
                        text = (choice.get("message") or {}).get("content") or ""
                        usage = obj.get("usage") or {}
                        finish_reason = choice.get("finish_reason")
                break
            except urllib.error.HTTPError as e:
                err_body = e.read().decode("utf-8", errors="replace")
                last_err = RuntimeError(f"gateway HTTP {e.code}: {err_body[:240]}")
                # Honor local gateway cooldown or upstream 429 rate-limit before giving up!
                if e.code == 429 and wait_try < 5:
                    m = re.search(r"transient_cooldown:(\d+(?:\.\d+)?)s", err_body)
                    sleep_s = min(16.0, (float(m.group(1)) + 0.6) if m else (3.0 * (wait_try + 1)))
                    time.sleep(sleep_s)
                    continue
                (call_dir / "error.txt").write_text(f"HTTP {e.code}: {err_body}", encoding="utf-8")
                raise last_err from e
        else:
            (call_dir / "error.txt").write_text(str(last_err), encoding="utf-8")
            raise last_err

        dt = time.time() - t0
        pt = int(usage.get("prompt_tokens") or 0)
        ct = int(usage.get("completion_tokens") or 0)
        rates = getattr(self, "rates", (4.5,7.0))
        cost_cny = round((pt * rates[0] + ct * rates[1]) / 1e6, 6)
        receipt = {
            "model": model,
            "usage": {
                "prompt_tokens": pt,
                "completion_tokens": ct,
                "total_tokens": int(usage.get("total_tokens") or (pt + ct)),
                "cost": cost_cny,
            },
            "prompt_tokens": pt,
            "completion_tokens": ct,
            "total_tokens": int(usage.get("total_tokens") or (pt + ct)),
            "cost": cost_cny,
            "elapsed_seconds": round(dt, 3),
            "seconds": round(dt, 3),
            "finish_reason": finish_reason,
        }
        (call_dir / "receipt.json").write_text(json.dumps(receipt, indent=2), encoding="utf-8")
        (call_dir / "output.txt").write_text(text, encoding="utf-8")
        return text
