"""Normalize agent traces into one step schema for failure analysis.

Step: {i, ts, kind, tool, args, ok, duration_ms, text}
  kind: assistant_text | tool_call | tool_result | hypothesis | code | experiment_result | feedback | error
Outputs steps.jsonl and trace_summary.json next to the run.
python -m quantevo.trace.normalize --run <run_id>
"""
from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path

from quantevo.contract import RUNS_DIR

EXCERPT = 1200


def _ex(s, n=EXCERPT):
    s = s if isinstance(s, str) else json.dumps(s, default=str)
    return s if len(s) <= n else s[:n] + f"...<{len(s)} chars>"


def pi_steps(session_file: Path) -> list[dict]:
    steps = []
    for line in session_file.read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        if r.get("type") != "message":
            continue
        m = r["message"]
        role = m.get("role")
        if role == "assistant":
            for c in m.get("content", []):
                if c.get("type") == "text" and c.get("text", "").strip():
                    steps.append({"ts": r["timestamp"], "kind": "assistant_text", "text": _ex(c["text"])})
                elif c.get("type") == "toolCall":
                    a = c.get("arguments") or {}
                    steps.append({"ts": r["timestamp"], "kind": "tool_call", "tool": c.get("name"), "id": c.get("id"),
                                  "path": a.get("path") if isinstance(a, dict) else None,
                                  "args": _ex(a, 3000)})
            if m.get("stopReason") == "error" or m.get("errorMessage"):
                steps.append({"ts": r["timestamp"], "kind": "error", "text": _ex(m.get("errorMessage", ""))})
        elif role == "toolResult":
            text = "".join(c.get("text", "") for c in m.get("content", []) if c.get("type") == "text")
            bash_fail = bool(re.search(r"Traceback \(most recent call last\)|Command exited with code [1-9]|Error:", text))
            steps.append({"ts": r["timestamp"], "kind": "tool_result", "tool": m.get("toolName"), "id": m.get("toolCallId"),
                          "ok": not m.get("isError") and not bash_fail, "is_error_flag": m.get("isError"),
                          "duration_ms": m.get("durationMs"), "text": _ex(text)})
    for i, s in enumerate(steps):
        s["i"] = i
    return steps


def pi_summary(steps: list[dict]) -> dict:
    calls = [s for s in steps if s["kind"] == "tool_call"]
    results = [s for s in steps if s["kind"] == "tool_result"]
    py_runs = [s for s in calls if s.get("tool") == "bash" and "python" in s.get("args", "")]
    writes = [s.get("path") for s in calls if s.get("tool") in ("write", "edit")]
    fails = [s for s in results if not s.get("ok")]
    first_fail = fails[0]["i"] if fails else None
    return {"steps": len(steps), "tool_calls": len(calls), "tool_counts": dict(Counter(s.get("tool") for s in calls)),
            "python_executions": len(py_runs), "failed_tool_results": len(fails), "first_failure_step": first_fail,
            "files_written": sorted({w for w in writes if w}), "assistant_messages": sum(s["kind"] == "assistant_text" for s in steps),
            "errors": [s["text"] for s in steps if s["kind"] == "error"][:5]}


def rdagent_steps(trace_json: Path) -> list[dict]:
    msgs = json.loads(trace_json.read_text(encoding="utf-8"))
    steps = []
    for m in msgs:
        tag, c, typ = m["tag"], m["content"], m["type"]
        loop = re.search(r"Loop_(\d+)", tag)
        base = {"ts": m["ts"], "tag": tag, "loop": int(loop.group(1)) if loop else None, "type": typ}
        if typ.endswith("Hypothesis") or "hypothesis generation" in tag:
            steps.append({**base, "kind": "hypothesis", "text": _ex(c.get("hypothesis") if isinstance(c, dict) else c, 3000),
                          "reason": _ex((c or {}).get("reason", "") if isinstance(c, dict) else "", 2000)})
        elif "feedback" in tag.lower() and isinstance(c, dict) and "decision" in c:
            steps.append({**base, "kind": "feedback", "decision": c.get("decision"), "text": _ex(c.get("reason", ""), 3000),
                          "observations": _ex(c.get("observations", ""), 2000), "new_hypothesis": _ex(c.get("new_hypothesis", ""), 1500)})
        elif "runner result" in tag or ("running" in tag and isinstance(c, dict) and c.get("result") is not None):
            steps.append({**base, "kind": "experiment_result", "result": c.get("result") if isinstance(c, dict) else None})
        elif "coder result" in tag or "coding" in tag:
            steps.append({**base, "kind": "code", "text": _ex(c, 4000)})
        elif typ.endswith("Error") or "error" in tag.lower():
            steps.append({**base, "kind": "error", "text": _ex(c, 2000)})
        else:
            steps.append({**base, "kind": "other", "text": _ex(c, 400)})
    for i, s in enumerate(steps):
        s["i"] = i
    return steps


def main(run_id: str) -> dict:
    d = RUNS_DIR / run_id
    sess = sorted((d / "trace" / "sessions").glob("*.jsonl")) if (d / "trace" / "sessions").exists() else []
    if sess:
        steps = pi_steps(sess[-1])
        summ = pi_summary(steps)
        summ["source"] = "pi session " + sess[-1].name
    elif (d / "trace" / "rdagent_trace.json").exists():
        steps = rdagent_steps(d / "trace" / "rdagent_trace.json")
        summ = {"steps": len(steps), "kinds": dict(Counter(s["kind"] for s in steps)),
                "loops": sorted({s["loop"] for s in steps if s.get("loop") is not None}),
                "decisions": [s.get("decision") for s in steps if s["kind"] == "feedback"], "source": "rdagent log"}
    else:
        raise SystemExit("no trace found")
    with open(d / "trace" / "steps.jsonl", "w", encoding="utf-8") as f:
        for s in steps:
            f.write(json.dumps(s, default=str) + "\n")
    (d / "trace" / "trace_summary.json").write_text(json.dumps(summ, indent=1, default=str), encoding="utf-8")
    return summ


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    print(json.dumps(main(ap.parse_args().run), indent=1, default=str)[:3000])
