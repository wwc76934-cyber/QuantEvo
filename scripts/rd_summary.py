"""Readable summary of an RD-Agent run trace: per loop hypothesis, factors, results, feedback."""
import json
import sys
from collections import Counter
from pathlib import Path

from quantevo.contract import RUNS_DIR

rid = sys.argv[1]
msgs = json.loads((RUNS_DIR / rid / "trace" / "rdagent_trace.json").read_text())
print("tags:", Counter((m["tag"].split(".")[-1], m["type"]) for m in msgs).most_common(40))
for m in msgs:
    t, c = m["tag"], m["content"]
    if not isinstance(c, dict):
        continue
    if m["type"].endswith("Hypothesis"):
        print("\n==", t, "HYPOTHESIS:", c.get("hypothesis"), "\n   reason:", str(c.get("reason"))[:500])
    if m["type"] == "QlibFactorExperiment" and ("runner" in t or "running" in t):
        tasks = [(st.get("factor_name"), st.get("factor_formulation")) for st in (c.get("sub_tasks") or []) if isinstance(st, dict)]
        print("\n==", t, "RUN tasks:", tasks)
        print("   result:", json.dumps(c.get("result"))[:800])
    if "feedback" in t.lower() and "decision" in c:
        print("\n==", t, "FEEDBACK decision:", c.get("decision"))
        for k in ("observations", "hypothesis_evaluation", "new_hypothesis", "reason"):
            print("   ", k, ":", str(c.get(k))[:700])
