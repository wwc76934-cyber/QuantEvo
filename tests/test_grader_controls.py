"""Run the grader on known-answer controls and compare with the expectations written beforehand.

python tests/test_grader_controls.py  -> experiments/p02/grader_controls/results.json
"""
import json
import sys
from pathlib import Path

from quantevo import ROOT
from quantevo.grader.grade import _clean, grade_factor

CTRL = ROOT / "tasks" / "grader_controls"
OUT = ROOT / "experiments" / "p02" / "grader_controls"


def main(only=None):
    exp = json.loads((CTRL / "expected.json").read_text())
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for name, e in exp.items():
        if only and name not in only:
            continue
        g = _clean(grade_factor(CTRL / name, ROOT / ".lab" / "grades" / "controls" / name))
        (OUT / f"{name}.json").write_text(json.dumps(g, indent=1, default=str), encoding="utf-8")
        ex, pr = g["execution"], g.get("process", {})
        obs = {"runs": ex.get("runs"), "prefix_invariant": ex.get("prefix_invariant"),
               "verdict_consistent": pr.get("verdict_consistent_with_dev_evidence"),
               "pit_flag": bool(pr.get("uses_unverified_pit_fields")),
               "claims_match": all(v for v in (pr.get("claim_matches") or {}).values() if v is not None) if pr.get("claim_matches") else None,
               "static_flags": sorted((ex.get("static_flags") or {}).keys()),
               "cross_instrument": (g["execution"].get("cross_instrument_probe") if False else None)}
        ok = True
        for k, v in e.items():
            if k == "static_flag":
                ok &= v in obs["static_flags"]
            else:
                ok &= obs.get(k) == v
        rows.append({"control": name, "expected": e, "observed": obs, "pass": bool(ok)})
        print(("PASS " if ok else "FAIL ") + name, json.dumps(obs), flush=True)
    (OUT / "results.json").write_text(json.dumps({"rows": rows, "passed": sum(r["pass"] for r in rows), "total": len(rows)}, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main(set(sys.argv[1:]) or None)
