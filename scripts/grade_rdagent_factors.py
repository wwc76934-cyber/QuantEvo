"""Grade every unique factor code an RD-Agent run produced, with the same grader as Pi.

python scripts/grade_rdagent_factors.py <run_id> [...]
There is no claims.json: RD-Agent reports a combined LightGBM backtest, not per-factor claims,
so only the execution and finance dimensions apply per factor.
"""
import json
import sys

from quantevo import ROOT
from quantevo.contract import LAB_RUNS, RUNS_DIR
from quantevo.grader.grade import _clean, grade_factor

for rid in sys.argv[1:]:
    subs = sorted((LAB_RUNS / rid / "submissions").glob("*"))
    out_dir = RUNS_DIR / rid / "factor_grades"
    out_dir.mkdir(exist_ok=True)
    for s in subs:
        if (out_dir / f"{s.name}.json").exists():
            continue
        g = _clean(grade_factor(s, ROOT / ".lab" / "grades" / rid / s.name))
        (out_dir / f"{s.name}.json").write_text(json.dumps(g, indent=1, default=str), encoding="utf-8")
        ex, fin = g["execution"], g.get("finance", {})
        print(rid, s.name, "runs", ex.get("runs"), "prefix", ex.get("prefix_invariant"), "hard", ex.get("hard_violations"),
              "dev", (fin.get("dev_2016_2023_h5") or {}).get("rank_ic", {}).get("mean") if fin.get("dev_2016_2023_h5") else None,
              "hold", (fin.get("holdout_2024_2025_h5") or {}).get("rank_ic", {}).get("mean") if fin.get("holdout_2024_2025_h5") else None,
              flush=True)
