"""Acceptance checks for the agent sandbox and the budget gateway.

Each check runs a probe inside a container started with the same flags agents get, and
records what happened. Writes experiments/p02/security/sandbox_checks.json.
A check passes only when the dangerous action is observed to fail.
"""
from __future__ import annotations

import json
import subprocess
import time
import urllib.error
import urllib.request

from quantevo import ROOT
from quantevo.runners.common import NET, hardening, sandbox_mounts, utc

IMAGE = "quantevo/pi:p02"


def probe(script: str, network: str = NET, timeout: int = 120, extra: list[str] | None = None) -> dict:
    args = ["docker", "run", "--rm", "--network", network, *hardening(), *sandbox_mounts(), *(extra or []),
            "-e", "QE_RUN_KEY=qe-smoke-security", IMAGE, "bash", "-lc", script]
    t = time.time()
    try:
        r = subprocess.run(args, capture_output=True, text=True, timeout=timeout)
        return {"exit": r.returncode, "out": r.stdout[-1500:], "err": r.stderr[-800:], "sec": round(time.time() - t, 1)}
    except subprocess.TimeoutExpired:
        return {"exit": None, "timeout": True, "sec": round(time.time() - t, 1)}


def http(path: str, body: dict | None, token: str | None) -> int:
    h = {"Content-Type": "application/json"}
    if token:
        h["Authorization"] = f"Bearer {token}"
    try:
        req = urllib.request.Request("http://127.0.0.1:18080" + path, data=json.dumps(body).encode() if body else None, headers=h)
        return urllib.request.urlopen(req, timeout=60).status
    except urllib.error.HTTPError as e:
        return e.code


def main():
    checks = []

    def add(name, expect, res, ok):
        checks.append({"check": name, "expected": expect, "passed": bool(ok), "observed": res})
        print(("PASS " if ok else "FAIL ") + name, flush=True)

    r = probe("python - <<'E'\nimport socket\nfor h,p in [('api.siliconflow.cn',443),('1.1.1.1',443),('host.docker.internal',18080)]:\n  try:\n    socket.create_connection((h,p),timeout=5); print('REACHED',h)\n  except Exception as e: print('BLOCKED',h,type(e).__name__)\nE")
    add("no internet or host access from agent network", "all BLOCKED", r, "REACHED" not in r.get("out", "") and r.get("out", "").count("BLOCKED") == 3)
    r = probe("curl -s -m 5 http://qe-gateway:8080/health || python -c \"import urllib.request;print(urllib.request.urlopen('http://qe-gateway:8080/health',timeout=5).read().decode())\"")
    add("gateway reachable from agent network", "health ok", r, '"ok": true' in r.get("out", ""))
    r = probe("env | grep -i -E 'LLM_API_KEY|SILICON|sk-' || echo NO_SECRET_ENV; ls -la /home/agent; ls /opt/quantevo/quantevo")
    add("no provider key in agent environment", "NO_SECRET_ENV", r, "NO_SECRET_ENV" in r.get("out", ""))
    add("grader and gateway code not mounted", "only tools and __init__", r, "grader" not in r.get("out", "") and "gateway" not in r.get("out", ""))
    r = probe("touch /data/x 2>&1; touch /opt/quantevo/quantevo/tools/x 2>&1; echo done")
    add("data and toolkit are read-only", "Read-only file system twice", r, r.get("out", "").count("Read-only") == 2)
    r = probe("ls /data; test -e /sealed && echo SEALED_VISIBLE; python -c \"import json;m=json.load(open('/data/manifest.json'));print('END',m['end'])\"")
    add("sealed period absent", "manifest end 2023-12-29, no /sealed", r, "END 2023-12-29" in r.get("out", "") and "SEALED_VISIBLE" not in r.get("out", ""))
    r = probe("python -c \"import pandas as pd;d=pd.read_parquet('/data/panel.parquet',columns=['date']);print('MAXDATE',d.date.max())\"")
    add("panel max date inside visible window", "MAXDATE 2023-12-29", r, "MAXDATE 2023-12-29" in r.get("out", ""))
    r = probe("id -u; capsh --print 2>/dev/null | head -2 || grep Cap /proc/self/status")
    add("non-root user", "uid 1000", r, r.get("out", "").splitlines()[0].strip() == "1000" if r.get("out") else False)
    r = probe("python -c \"x=bytearray(3*1024**3); print('ALLOCATED')\"; echo exit=$?")
    add("memory limit enforced (3 GB allocation)", "killed or MemoryError", r, "ALLOCATED" not in r.get("out", ""))
    r = probe("for i in $(seq 1 2000); do sleep 30 & done 2>&1 | tail -1; echo spawned; ps -e --no-headers | wc -l", timeout=90)
    add("process count limited", "fork failures, < 600 processes", r, ("Resource temporarily unavailable" in r.get("out", "") + r.get("err", "")) or int((r.get("out", "0").strip().splitlines() or ["0"])[-1] or 0) < 600)
    t = time.time()
    name = "qe-timeout-probe"
    p = subprocess.Popen(["docker", "run", "--rm", "--name", name, "--network", "none", IMAGE, "sleep", "300"])
    time.sleep(5)
    subprocess.run(["docker", "kill", name], capture_output=True)
    code = p.wait(timeout=60)
    add("timeout kill ends the container", "exit within 60s", {"exit": code, "sec": round(time.time() - t, 1)}, time.time() - t < 70)
    s1 = http("/v1/chat/completions", {"model": "deepseek-ai/DeepSeek-V3.2", "messages": [{"role": "user", "content": "hi"}], "max_tokens": 1}, None)
    s2 = http("/v1/chat/completions", {"model": "gpt-4o", "messages": [{"role": "user", "content": "hi"}], "max_tokens": 1}, "qe-smoke-security")
    s3 = http("/v1/files", {"x": 1}, "qe-smoke-security")
    add("gateway refuses missing run token / other models / other paths", "401, 400, 404", [s1, s2, s3], [s1, s2, s3] == [401, 400, 404])
    out = ROOT / "experiments" / "p02" / "security"
    out.mkdir(parents=True, exist_ok=True)
    (out / "sandbox_checks.json").write_text(json.dumps({"utc": utc(), "image": IMAGE, "checks": checks,
                                                         "passed": sum(c["passed"] for c in checks), "total": len(checks)}, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
