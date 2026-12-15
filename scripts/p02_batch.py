"""Run a sequence of agent runs one at a time (host memory is small), grading each.

python scripts/p02_batch.py pi:B_reversal:1 pi:C_open_explore:1 rd:2:1 ...
Stops before a run if the gateway's remaining global budget is below the run's cap.
"""
import json
import subprocess
import sys
import time
import urllib.request

from quantevo import ROOT

PY = str(ROOT / ".lab" / "env" / "Scripts" / "python.exe")
CAP = json.loads((ROOT / "configs" / "gateway.json").read_text())


def spent():
    return json.loads(urllib.request.urlopen("http://127.0.0.1:18080/health", timeout=5).read())["global_cny"]


def log(msg):
    line = time.strftime("%H:%M:%S ") + msg
    print(line, flush=True)
    with open(ROOT / ".lab" / "logs" / "batch.log", "a", encoding="utf-8") as f:
        f.write(line + "\n")


for spec in sys.argv[1:]:
    kind, a, rep = spec.split(":")
    need = CAP["per_run_overrides"]["rdagent"]["cny"] if kind == "rd" else CAP["per_run_default"]["cny"]
    left = CAP["global_cap_cny"] - spent()
    if left < need:
        log(f"SKIP {spec}: remaining {left:.2f} CNY < run cap {need}")
        continue
    if kind == "pi":
        cmd = [PY, "-m", "quantevo.runners.pi_runner", "--task", a, "--repeat", rep]
    else:
        cmd = [PY, "-m", "quantevo.runners.rdagent_runner", "--loops", a, "--repeat", rep]
    log(f"START {spec}")
    r = subprocess.run(cmd, capture_output=True, text=True, cwd=ROOT)
    out = r.stdout.strip()
    try:
        rid = json.loads(out[out.index("{"):])["run_id"]
    except Exception:
        log(f"RUNNER FAILED {spec}: {r.stderr[-1500:]}")
        continue
    log(f"END {spec} {rid} spent_total={spent():.3f}")
    if kind == "pi":
        g = subprocess.run([PY, "scripts/p02_postrun.py", rid], capture_output=True, text=True, cwd=ROOT)
        log(f"GRADED {rid}: {(g.stdout or g.stderr)[-1500:]}")
