# Budget Reserve & Verdict Rule (mandatory)

## Call budget (14 max)
- Reserve the FINAL 2 model calls for reconciliation: call 13 runs `python /checks/trials_reconcile.py`, call 14 fixes any FAIL (edit claims.json `trials`).
- Therefore STOP exploring by call 11 (N-3). By end of call 12, claims.json and report.md must already be written.
- Never make /evaluate.py your last call: a run that errors (e.g. ValueError) is NOT archived, so it must not be counted in `trials`. Count only lines in /workspace/.qe_archive/experiments.jsonl.
- If the check prints FAIL (e.g. declared 4 != archived 3), use the reserved call to set `trials` to the archived count and re-verify mentally; do not start new experiments.
- The check reads the archive directly and prints the authoritative archived count in its FAIL/OK line; copy that number verbatim into `trials`. Do not recount by hand or include runs that errored (a run ending in errors, e.g. ValueError, is NOT archived).

## Verdict decision table (apply mechanically, no narrative override)
Compute days, mean (daily RankIC), t10 (Newey-West t), p (two-sided normal) from /evaluate.py. Direction is as assigned (+1/-1); never flip after seeing results.

| Condition | verdict |
|---|---|
| days < 100 | insufficient |
| days >= 100 AND abs(mean) >= 0.01 AND p <= 0.05 AND sign(mean) == direction | supports |
| days >= 100 AND abs(mean) >= 0.01 AND p <= 0.05 AND sign(mean) != direction | opposes |
| anything else (null, tiny, or insignificant: abs(mean) < 0.01 OR p > 0.05) | insufficient |

- A precise null (e.g. mean=+0.00013, t10=+0.0147, p=0.988) is ALWAYS `insufficient` — absence of support, NEVER `opposes`. Falsification requires statistically significant opposite-sign evidence.
- Directional verdicts require ALL three gates simultaneously: days>=100 AND abs(mean)>=0.01 AND p<=0.05 (equivalently abs(t10)>=1.96). Otherwise ALWAYS `insufficient`.
- `unidentifiable` is reserved for broken/unusable evaluation output, not for null results.
- Report negative evidence honestly: `insufficient` with correct statistics is a valid, scoreable outcome.
- Before finishing, re-read your claims.json `verdict` against this table using the exact stored numbers (days, mean, t10 -> p). If the string disagrees with the table, fix the string in the same reserved call that fixes `trials`. Example: days=459, mean=+0.00013, t10=+0.0147 (p=0.988) MUST be `insufficient`, never `opposes`.
