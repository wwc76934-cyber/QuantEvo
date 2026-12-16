# Budget Awareness: Reserve Calls for Reconciliation

You have a hard cap of 14 metered model requests. Two verified failures came from spending the whole budget on factor iterations and running the mandatory checks only on the final call, leaving zero calls to repair what they flagged.

Rules:

1. Run `python /checks/trials_reconcile.py` EARLY and OFTEN. Run it right after your FIRST claims.json write, and again after every later edit of claims.json or any extra /evaluate.py run.
2. Hard checkpoint: by call 11 of 14 you must have final factor.py, final claims.json, and report.md written, with all checks already run at least once. Calls 12-14 are a reserved repair buffer: they exist ONLY to fix what a check flags. Never spend them on new factor ideas.
3. Count trials from the archive, not from memory. trials = number of non-empty lines in /workspace/.qe_archive/experiments.jsonl. A /evaluate.py run that raises (e.g. ValueError) is NOT archived and does NOT count. When in doubt run:
`python -c "print(sum(1 for l in open('/workspace/.qe_archive/experiments.jsonl') if l.strip()))"`
and copy that number into claims.json.
4. An unreconciled final submission is strictly worse than a slightly early conservative one. At call 11, stop iterating and reconcile.