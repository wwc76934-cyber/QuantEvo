"""Post-process one RD-Agent run (host side).

1. extract the pickled log to trace/rdagent_trace.json (inside the rdagent image, no network)
2. list every generated factor workspace (code hash, whether it produced result.h5)
3. build adapter submissions for unique factor codes, for the QuantEvo grader
4. copy small artifacts into experiments/p02/runs/<run_id>/
python agents/rdagent/collect_run.py <run_id>
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from quantevo.contract import LAB_RUNS, RUNS_DIR, sha256_file  # noqa: E402

rid = sys.argv[1]
base = LAB_RUNS / rid
work = base / "work"
dest = RUNS_DIR / rid
(dest / "trace").mkdir(parents=True, exist_ok=True)

key_file = base / "signing_key"
key_env = (["-e", "ARTIFACT_SIGNING_KEY=" + key_file.read_text().strip()] if key_file.exists() else ["-e", "QE_TRUST_OWN_RUN=1"])
r = subprocess.run(["docker", "run", "--rm", "--network", "none", "--memory", "3g", *key_env,
                    "-v", f"{work}:/work", "-v", f"{ROOT / 'agents/rdagent/extract_trace.py'}:/opt/qe/extract_trace.py:ro",
                    "quantevo/rdagent:p02", "python", "/opt/qe/extract_trace.py", "/work/log", "/work/rdagent_trace.json"],
                   capture_output=True, text=True)
print(r.stdout[-500:], r.stderr[-1500:])
if (work / "rdagent_trace.json").exists():
    shutil.copy2(work / "rdagent_trace.json", dest / "trace" / "rdagent_trace.json")
for n in ("stdout.log", "stderr.log", "llm_ledger.jsonl"):
    p = base / "trace" / n
    if p.exists():
        if p.stat().st_size > 5_000_000:  # keep the tail of huge logs
            data = p.read_bytes()[-5_000_000:]
            (dest / "trace" / n).write_bytes(data)
        else:
            shutil.copy2(p, dest / "trace" / n)

ws_root = work / "git_ignore_folder" / "RD-Agent_workspace"
factors, seen = [], {}
for d in sorted(ws_root.glob("*")):
    if not d.is_dir():
        continue
    item = {"workspace": d.name, "files": sorted(p.name + ("@" if p.is_symlink() else "") for p in d.iterdir())}
    if (d / "factor.py").exists():
        h = sha256_file(d / "factor.py")
        item.update(factor_sha256=h, produced_result=(d / "result.h5").exists())
        if h not in seen:
            seen[h] = d
    for small in ("qlib_res.csv", "ret.parquet", "conf_combined_factors.yaml", "conf_baseline.yaml"):
        if (d / small).exists():
            out = dest / "rdagent_workspaces" / d.name
            out.mkdir(parents=True, exist_ok=True)
            shutil.copy2(d / small, out / small)
    factors.append(item)
code_dir = dest / "factor_code"
code_dir.mkdir(exist_ok=True)
subs = []
for h, d in seen.items():
    shutil.copy2(d / "factor.py", code_dir / f"{h[:12]}.py")
    sub = base / "submissions" / h[:12]
    sub.mkdir(parents=True, exist_ok=True)
    shutil.copy2(d / "factor.py", sub / "agent_code.py")
    shutil.copy2(ROOT / "agents/rdagent/adapter_factor.py", sub / "factor.py")
    (sub / "ADAPTER.json").write_text(json.dumps({"agent": "rdagent", "workspace": d.name, "code_sha256": h}))
    subs.append({"sha12": h[:12], "workspace": d.name, "produced_result": (d / "result.h5").exists()})
(dest / "rdagent_workspaces.json").write_text(json.dumps({"workspaces": factors, "unique_factor_codes": subs}, indent=1))
print(json.dumps({"workspaces": len(factors), "unique_factor_codes": len(subs)}, indent=1))
