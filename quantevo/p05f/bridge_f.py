"""Container-side Pi loopback bridge (`quantevo/p05f/bridge_f.py`).

Runs strictly inside `--network none --read-only` Docker Pi container.
Holds ZERO cloud API keys, ZERO raw financial data, and ZERO HMAC signing keys.
Supports BOTH:
- Full OpenAI multi-tool-call assistant responses (from real autonomous LLMs), AND
- Simple single-action dicts (for operator-assisted or scripted-replay fixtures).
"""
import json
import os
import signal
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path


class Gateway(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        size = int(self.headers["Content-Length"])
        if size > 4_000_000:
            return self.send_error(413)
        req = json.loads(self.rfile.read(size))
        print(json.dumps([self.path, req], ensure_ascii=False), flush=True)
        raw_line = sys.stdin.readline()
        if not raw_line:
            os.killpg(proc.pid, signal.SIGKILL)
            return
        answer = json.loads(raw_line)
        if answer.get("interrupt"):
            os.killpg(proc.pid, signal.SIGKILL)
            return
        if "fault" in answer:
            return self.send_error(int(answer["fault"]))
        is_model = self.path == "/v1/chat/completions"
        if is_model:
            model_name = answer.get("model") or req.get("model") or "local-replay"
            usage = answer.get("usage")
            delta = {"role": "assistant"}
            has_tools = False
            if "tool_calls" in answer and answer["tool_calls"]:
                has_tools = True
                if answer.get("content"):
                    delta["content"] = answer["content"]
                tcs = []
                for i, tc in enumerate(answer["tool_calls"]):
                    fn = tc.get("function") or {}
                    args_val = fn.get("arguments")
                    if not isinstance(args_val, str):
                        args_val = json.dumps(args_val or {}, ensure_ascii=False)
                    tcs.append({
                        "index": i,
                        "id": tc.get("id") or f"call_{i}",
                        "type": "function",
                        "function": {"name": fn.get("name", ""), "arguments": args_val},
                    })
                delta["tool_calls"] = tcs
            elif "name" in answer:
                has_tools = True
                delta["tool_calls"] = [{
                    "index": 0,
                    "id": answer.get("id") or "call_0",
                    "type": "function",
                    "function": {
                        "name": answer["name"],
                        "arguments": json.dumps(answer.get("args", {}), ensure_ascii=False),
                    },
                }]
            else:
                delta["content"] = answer.get("content", answer.get("text", ""))

            def chunk(d, end=None, u=None):
                obj = {
                    "id": answer.get("response_id") or "p05f-chunk",
                    "object": "chat.completion.chunk",
                    "model": model_name,
                    "created": 1,
                    "choices": [{"index": 0, "delta": d, "finish_reason": end}],
                }
                if u is not None:
                    obj["usage"] = u
                return "data: " + json.dumps(obj, ensure_ascii=False) + "\n\n"

            data = (
                chunk(delta)
                + chunk({}, "tool_calls" if has_tools else "stop", u=usage)
                + "data: [DONE]\n\n"
            ).encode("utf-8")
        else:
            data = json.dumps(answer, ensure_ascii=False).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream" if is_model else "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


if __name__ == "__main__":
    home = Path("/tmp/home/.pi/agent")
    home.mkdir(parents=True, exist_ok=True)
    models_bytes = Path("/config/models.json").read_bytes()
    (home / "models.json").write_bytes(models_bytes)
    models_cfg = json.loads(models_bytes.decode("utf-8"))
    model_id = models_cfg["providers"]["qe"]["models"][0]["id"]

    server = HTTPServer(("127.0.0.1", 8199), Gateway)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    args = [
        "pi", "--mode", "json", "--session-dir", "/trace/sessions",
        "--provider", "qe", "--model", model_id,
        "--tools", "read,bash,edit,write", "-ns", "-nc", "--no-mcp", "--offline",
    ]
    if Path("/config/native-pair").exists():
        args[args.index("--tools")+1] = "define_pair,measure_pair,portfolio,interpret"
    if Path("/config/p1").exists():
        args[args.index("--tools")+1] += ",unavailable"
    if Path("/config/ext.ts").exists():
        args += ["-e", "/config/ext.ts"]
    if Path("/trace/sessions").is_dir() and list(Path("/trace/sessions").rglob("*.jsonl")):
        args += ["--continue"]
    with open("/trace/events.jsonl", "ab") as out:
        proc = subprocess.Popen(
            args + [Path("/config/prompt").read_text(encoding="utf-8")],
            stdin=subprocess.DEVNULL,
            stdout=out,
            start_new_session=True,
        )
        raise SystemExit(proc.wait())
