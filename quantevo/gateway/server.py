"""Budget-gated OpenAI-compatible relay.

Why it exists
- Agents and their generated code never see the real key. Clients send `Bearer qe-<run_tag>`;
  the relay swaps in the real key and records usage under that run tag.
- One hard global cap in CNY, plus per-run caps on calls, tokens and CNY. Failed calls count.
- Every request and response body is stored, so model-level traces exist for any harness.

It runs inside its own container on two networks: an internal one shared with agent
containers (no internet) and the default bridge (to reach the provider only).
Standard library only.
"""
from __future__ import annotations

import json
import os
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

CFG = json.loads(Path(os.environ.get("QE_GATEWAY_CONFIG", "/config/gateway.json")).read_text())
UPSTREAM = os.environ["LLM_BASE_URL"].rstrip("/")
KEY = os.environ["LLM_API_KEY"]
LEDGER_DIR = Path(os.environ.get("QE_LEDGER_DIR", "/ledger"))
LEDGER_DIR.mkdir(parents=True, exist_ok=True)
LOCK = threading.Lock()
LEDGER = LEDGER_DIR / "ledger.jsonl"


def _price(model: str) -> dict:
    return CFG["prices_cny_per_mtok"].get(model) or CFG["prices_cny_per_mtok"]["default"]


def _totals() -> dict:
    tot = {"cny": 0.0, "by_run": {}}
    if LEDGER.exists():
        for line in LEDGER.read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            tot["cny"] += r.get("cost_cny", 0.0)
            b = tot["by_run"].setdefault(r["run"], {"cny": 0.0, "calls": 0, "tokens": 0})
            b["cny"] += r.get("cost_cny", 0.0)
            b["calls"] += 1
            b["tokens"] += r.get("total_tokens", 0)
    return tot


STATE = _totals()
PROVIDER_DOWN: dict = {}
STRICT = CFG.get('strict')
if STRICT:
    from reserve import Book
    BOOK = Book(LEDGER_DIR / 'p03.db', STRICT, CFG['prior'])


def _cost(model: str, usage: dict) -> float:
    p = _price(model)
    pt = usage.get("prompt_tokens", 0) or 0
    ct = usage.get("completion_tokens", 0) or 0
    # Conservative: cached prompt tokens are billed at the full input price.
    return (pt * p["input"] + ct * p["output"]) / 1e6


def _limits(run: str) -> dict:
    lim = dict(CFG["per_run_default"])
    for pref, v in CFG.get("per_run_overrides", {}).items():
        if run.startswith(pref):
            lim.update(v)
    return lim


def _check(run: str) -> str | None:
    if STATE["cny"] >= CFG["global_cap_cny"]:
        return f"global budget exhausted ({STATE['cny']:.4f} >= {CFG['global_cap_cny']} CNY)"
    b = STATE["by_run"].get(run, {"cny": 0, "calls": 0, "tokens": 0})
    lim = _limits(run)
    if b["cny"] >= lim["cny"]:
        return f"run budget exhausted ({b['cny']:.4f} >= {lim['cny']} CNY)"
    if b["calls"] >= lim["calls"]:
        return f"run call cap reached ({b['calls']} >= {lim['calls']})"
    if b["tokens"] >= lim["tokens"]:
        return f"run token cap reached ({b['tokens']} >= {lim['tokens']})"
    return None


def _record(run: str, rec: dict, req_body: bytes, resp_body: bytes) -> None:
    with LOCK:
        b = STATE["by_run"].setdefault(run, {"cny": 0.0, "calls": 0, "tokens": 0})
        b["cny"] += rec["cost_cny"]
        b["calls"] += 1
        b["tokens"] += rec.get("total_tokens", 0)
        STATE["cny"] += rec["cost_cny"]
        rec["seq"] = b["calls"]
        rec["run_cny_after"] = round(b["cny"], 6)
        rec["global_cny_after"] = round(STATE["cny"], 6)
        d = LEDGER_DIR / "bodies" / run
        d.mkdir(parents=True, exist_ok=True)
        stem = f"{b['calls']:05d}"
        (d / f"{stem}.req.json").write_bytes(req_body)
        (d / f"{stem}.resp.txt").write_bytes(resp_body)
        with open(LEDGER, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec) + "\n")


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def end_headers(self):
        if STRICT:
            self.send_header("Connection", "close")
        super().end_headers()

    def log_message(self, *a):  # quiet
        pass

    def _send(self, code: int, obj: dict) -> None:
        data = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _run_tag(self) -> str | None:
        auth = self.headers.get("Authorization", "")
        tok = auth.split(" ", 1)[1] if " " in auth else ""
        if not tok.startswith("qe-") or len(tok) > 120:
            return None
        return "".join(c for c in tok[3:] if c.isalnum() or c in "-_.") or None

    def do_GET(self):
        if STRICT:
            return self._send(404, {})
        if self.path.rstrip("/").endswith("/health"):
            return self._send(200, {"ok": True, "global_cny": round(STATE["cny"], 6), "cap": CFG["global_cap_cny"]})
        if self.path.rstrip("/").endswith("/models"):
            return self._send(200, {"object": "list", "data": [{"id": m, "object": "model"} for m in CFG["allowed_models"]]})
        if self.path.startswith("/budget"):
            return self._send(200, STATE)
        self._send(404, {"error": "not found"})

    def do_POST(self):
        run = self._run_tag()
        n = int(self.headers.get("Content-Length", "0"))
        if STRICT:
            self.close_connection = True
            import hashlib
            token = self.headers.get('Authorization','')
            grant = Path('/tickets') / hashlib.sha256(token.encode()).hexdigest()
            if not 0 < n < 2_000_000 or not grant.is_file():
                return self._send(403,{})
            scope=json.loads(grant.read_text())
            run=scope['run']
        body = self.rfile.read(n)
        if run is None:
            return self._send(401, {"error": {"message": "use Bearer qe-<run_tag>"}})
        path = self.path
        if path.startswith("/v1"):
            path = path[3:]
        if path not in ("/chat/completions", "/embeddings"):
            return self._send(404, {"error": {"message": f"path {path} not allowed"}})
        try:
            req = json.loads(body)
        except Exception:
            return self._send(400, {"error": {"message": "invalid json"}})
        if STRICT:
            if path!='/chat/completions' or not isinstance(req,dict) or req.get('model')!=CFG['allowed_models'][0]:
                return self._send(400,{})
            req={k:v for k,v in req.items() if k in ('messages','model','tools','tool_choice','stream')}
            req.update(n=1,temperature=0.5,max_tokens=STRICT['output'])
        model = req.get("model", "")
        model = CFG.get("model_aliases", {}).get(model, model)
        req["model"] = model
        if model not in CFG["allowed_models"]:
            return self._send(400, {"error": {"message": f"model {model} not allowed; allowed {CFG['allowed_models']}"}})
        with LOCK:
            reason = PROVIDER_DOWN.get("reason") or _check(run)
        if reason:
            down = bool(PROVIDER_DOWN)
            code = 403 if STRICT else 503 if down else 429
            _record(run, {"ts": time.time(), "run": run, "model": model, "path": path, "status": code,
                          "refused": ("provider: " if down else "") + reason, "cost_cny": 0.0, "total_tokens": 0}, body, b"")
            return self._send(code, {"error": {"message": "QuantEvo gateway: " + reason,
                                               "type": "provider_unavailable" if down else "budget_exhausted"}})
        stream = bool(req.get("stream"))
        if path == "/chat/completions":
            if stream:
                req["stream_options"] = {"include_usage": True}
            mx = CFG.get("max_tokens_cap")
            if mx and (req.get("max_tokens") or 0) > mx:
                req["max_tokens"] = mx
        fwd = json.dumps(req).encode()
        t0 = time.time()
        up = urllib.request.Request(UPSTREAM + path, data=fwd, method="POST",
                                    headers={"Authorization": f"Bearer {KEY}", "Content-Type": "application/json"})
        usage, status, chunks = {}, 0, []
        if STRICT:
            try:
                ticket=BOOK.reserve(run,scope['task'],scope['deadline'])
            except ValueError as exc:
                return self._send(403,{'error':{'message':str(exc)}})
        try:
            resp = urllib.request.urlopen(up, timeout=CFG.get("upstream_timeout_s", 600))
            status = resp.status
            self.send_response(status)
            self.send_header("Content-Type", resp.headers.get("Content-Type", "application/json"))
            if stream:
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
                    if STRICT and line.strip() == b'data: [DONE]':
                        continue
                    self.wfile.write(f"{len(line):X}\r\n".encode() + line + b"\r\n")
                    self.wfile.flush()
                if not STRICT:
                    self.wfile.write(b"0\r\n\r\n")
            else:
                data = resp.read()
                chunks.append(data)
                try:
                    usage = json.loads(data).get("usage") or {}
                except Exception:
                    usage = {}
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
        except urllib.error.HTTPError as e:
            status = e.code
            data = e.read()
            if status in (401, 402, 403):
                # Fail fast: a bad key or an empty balance will not fix itself. Refuse every later
                # call until the gateway is restarted (added after 402s on 2026-12-14 16:22 UTC
                # made RD-Agent retry 10 times per call and Pi runs fail one after another).
                PROVIDER_DOWN["reason"] = f"provider returned {status}; gateway stopped forwarding until restart"
            chunks.append(data)
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        except Exception as e:  # network error / timeout
            status = 599
            chunks.append(repr(e).encode())
            try:
                self._send(502, {"error": {"message": f"upstream error: {e!r}"}})
            except Exception:
                pass
        finally:
            rec = {"ts": t0, "run": run, "model": model, "path": path, "status": status, "stream": stream,
                   "latency_s": round(time.time() - t0, 3),
                   "prompt_tokens": usage.get("prompt_tokens", 0), "completion_tokens": usage.get("completion_tokens", 0),
                   "cached_tokens": (usage.get("prompt_tokens_details") or {}).get("cached_tokens", 0),
                   "total_tokens": usage.get("total_tokens", 0), "usage_missing": not usage,
                   "cost_cny": round(_cost(model, usage), 8)}
            if not usage and status == 200 and path == "/chat/completions":
                # Unknown usage on a success: charge a conservative estimate rather than zero.
                est_in = len(fwd) / 2.5
                est_out = req.get("max_tokens") or 4096
                p = _price(model)
                rec["cost_cny"] = round((est_in * p["input"] + est_out * p["output"]) / 1e6, 8)
                rec["cost_estimated"] = True
            if STRICT:
                c,t,state=BOOK.settle(ticket,status,usage)
                rec.update(ticket=ticket,book_state=state,cost_cny=c/1e6,reserved_or_used_tokens=t)
            _record(run, rec, fwd, b"".join(chunks))
            if STRICT and stream and status == 200:
                # Allow the next turn only after accounting for this one.
                self.wfile.write(b"e\r\ndata: [DONE]\n\n\r\n0\r\n\r\n")


def main():
    port = int(os.environ.get("QE_GATEWAY_PORT", "8080"))
    srv = ThreadingHTTPServer(("0.0.0.0", port), Handler)
    print(f"gateway on :{port} cap={CFG['global_cap_cny']} CNY spent={STATE['cny']:.4f}", flush=True)
    srv.serve_forever()


if __name__ == "__main__":
    main()
