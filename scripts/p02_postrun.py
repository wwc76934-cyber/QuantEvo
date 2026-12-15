"""After a run: normalize its trace and grade it. python scripts/p02_postrun.py <run_id> [...]"""
import json
import sys

from quantevo.grader.grade import _clean, grade_run
from quantevo.trace.normalize import main as normalize

for rid in sys.argv[1:]:
    try:
        s = normalize(rid)
        print(rid, "trace", json.dumps(s, default=str)[:600])
    except SystemExit as e:
        print(rid, "trace", e)
    g = _clean(grade_run(rid))
    keep = {k: g[k] for k in g if k in ("review", "repair", "audit")}
    if "factor" in g:
        f = g["factor"]
        keep["execution"] = {k: f["execution"].get(k) for k in ("runs", "prefix_invariant", "hard_violations", "static_flags", "fields_accessed")}
        p = f.get("process", {})
        keep["process"] = {k: p.get(k) for k in ("verdict", "trials_reported", "claim_matches", "verdict_consistent_with_dev_evidence", "uses_unverified_pit_fields", "log_rounds")}
        fin = f.get("finance", {})
        keep["finance"] = {"dev": (fin.get("dev_2016_2023_h5") or {}).get("rank_ic"), "dev_t": (fin.get("dev_2016_2023_h5") or {}).get("rank_ic_t_nw"),
                           "hold": (fin.get("holdout_2024_2025_h5") or {}).get("rank_ic"), "hold_t": (fin.get("holdout_2024_2025_h5") or {}).get("rank_ic_t_nw"),
                           "supports": fin.get("holdout_supports")}
    print(rid, "grade", json.dumps(keep, default=str, indent=1))
