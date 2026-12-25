"""Scripted OpenAI-compatible stub for offline plumbing tests. NOT a model: it proves that the
agent loop, tools, ledger and UI are wired, never that a real model can do research."""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import sys

F1 = "rank(safe_div(amount, rolling_mean(amount, 20)))"
F2 = "rank(-rolling_mean(turn, 20))"
STEPS = [
    ("quant_check_leakage", {"formula": F1}),
    ("quant_evaluate_factor", {"formula": F1, "title": "20日异常放量", "hypothesis": "放量代表关注度，预期正向"}),
    ("quant_evaluate_factor", {"formula": F2, "title": "低换手对照", "hypothesis": "低换手预期正向", "parent_id": "@first"}),
    ("quant_run_backtest", {"formula": F2, "title": "低换手回测", "period": "validate"}),
    ("quant_save_report", {"title": "离线管道测试报告", "markdown": "# 离线管道测试\n\n这是脚本替身生成的内容，不是模型结论。\n\n$$IC_t=\\mathrm{corr}(\\mathrm{rank}(f_t),\\mathrm{rank}(r_{t+1,t+6}))$$\n"}),
]
FINAL = ("**离线替身回复（不是真实模型）。** 工具链已跑通：未来函数检查、两次因子评估、一次回测、一份报告。\n\n"
         "| 步骤 | 状态 |\n|---|---|\n| 因子评估 | 完成 |\n| 回测 | 完成 |\n\n公式 $IC=\\mathrm{corr}(f, r)$。")


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["content-length"])))
        messages = body["messages"]
        last_user = max(i for i, m in enumerate(messages) if m["role"] == "user")
        done = [m for m in messages[last_user:] if m["role"] == "tool"]
        self.send_response(200)
        self.send_header("content-type", "text/event-stream")
        self.end_headers()

        def emit(delta, finish=None, usage=None):
            chunk = {"id": "stub", "object": "chat.completion.chunk", "model": body["model"],
                     "choices": [] if usage else [{"index": 0, "delta": delta, "finish_reason": finish}]}
            if usage:
                chunk["usage"] = usage
            self.wfile.write(f"data: {json.dumps(chunk, ensure_ascii=False)}\n\n".encode())

        first_turn = sum(m["role"] == "user" for m in messages) == 1
        if first_turn and len(done) < len(STEPS):
            name, args = STEPS[len(done)]
            if args.get("parent_id") == "@first":
                content = done[1]["content"]
                text = content if isinstance(content, str) else content[0]["text"]
                args = {**args, "parent_id": json.loads(text).get("experiment_id", "")}
            emit({"role": "assistant", "tool_calls": [{"index": 0, "id": f"call_{len(done)}", "type": "function",
                                                       "function": {"name": name, "arguments": json.dumps(args, ensure_ascii=False)}}]})
            emit({}, "tool_calls")
        else:
            for i in range(0, len(FINAL), 12):
                emit({"content": FINAL[i:i + 12]})
            emit({}, "stop")
        emit({}, usage={"prompt_tokens": 1500, "completion_tokens": 120, "total_tokens": 1620})
        self.wfile.write(b"data: [DONE]\n\n")


ThreadingHTTPServer(("127.0.0.1", int(sys.argv[1])), Handler).serve_forever()
