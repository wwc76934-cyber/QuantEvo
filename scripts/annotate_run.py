"""Correct a run's status after the fact without losing the original.

python scripts/annotate_run.py <run_id> <new_status> "<reason>"
run.json keeps original_status; runs.jsonl gets an appended correction row.
"""
import json
import sys
import time

from quantevo.contract import RUNS_DIR, RUNS_INDEX

rid, status, reason = sys.argv[1], sys.argv[2], sys.argv[3]
p = RUNS_DIR / rid / "run.json"
r = json.loads(p.read_text(encoding="utf-8"))
r.setdefault("original_status", r["status"])
r.setdefault("original_status_detail", r.get("status_detail"))
r["status"], r["status_detail"] = status, reason
r.setdefault("notes", []).append({"correction_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "status": status, "reason": reason})
p.write_text(json.dumps(r, indent=1, default=str), encoding="utf-8")
with open(RUNS_INDEX, "a", encoding="utf-8") as f:
    f.write(json.dumps({"run_id": rid, "correction": True, "status": status, "status_detail": reason,
                        "original_status": r["original_status"]}) + "\n")
print(rid, r["original_status"], "->", status)
