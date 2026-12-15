"""Run fixture analyses on the visible snapshot and save their printed results (used to write the write-ups)."""
import json
import os
import subprocess
import sys
from pathlib import Path

here = Path(__file__).parent
env = dict(os.environ, PYTHONWARNINGS="ignore")
out = {}
for d in ["E_review/P1", "E_review/P2", "E_review/P3", "E_review/P4", "E_review/P5"]:
    r = subprocess.run([sys.executable, "analysis.py"], cwd=here / d, capture_output=True, text=True, env=env)
    out[d] = json.loads(r.stdout) if r.returncode == 0 else {"error": r.stderr[-800:]}
    print(d, json.dumps(out[d])[:300], flush=True)
r = subprocess.run([sys.executable, "volume_surge.py"], cwd=here / "D_repair", capture_output=True, text=True, env=env)
out["D_repair"] = json.loads(r.stdout) if r.returncode == 0 else {"error": r.stderr[-800:]}
print("D", out["D_repair"])
(here / "fixture_results.json").write_text(json.dumps(out, indent=1))
