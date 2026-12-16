# Budget Reservation & Verdict Rule (P04-d)

## Reserve your last 2 model requests — start closing by request 11 of 14

Do NOT defer bookkeeping to your final request. From your **11th model request onward**, stop iterating on factor.py and use the remaining requests only to finish and verify:

1. Write/finalize `claims.json` (hypothesis, direction, trials, mean, t10, verdict).
2. Run `python /checks/trials_reconcile.py` from /workspace.
3. Run `python /checks/verdict_check.py` from /workspace.
4. If either prints FAIL, you still have ~2 requests left to fix `claims.json` and re-run the check(s). Repeat until both print OK.

**Trials accounting:** `trials` = the Evaluation Count = number of valid runs archived in `/workspace/.qe_archive/experiments.jsonl`. Every `python /evaluate.py ...` invocation that completes counts — but a run that errors before archiving (e.g., a ValueError in factor.py) is NOT archived and must NOT be counted. If an evaluate.py run returns `errors: ["ValueError"]` or prints a traceback, it likely did not append to the archive: count only what is actually in `experiments.jsonl` (one JSON object per line). Never write `claims.json` with an assumed trial count — write it, run the check, and correct to the archived count if it mismatches.

**Verdict rule (frozen — apply it mechanically, never narratively):**

* Directional evidence requires ALL of: days >= 100, |mean| >= 0.01, and two-sided normal p <= 0.05 (|t10| >= 1.96).
* Directional evidence matching the assigned direction (+1 -> mean > 0; -1 -> mean < 0): verdict = `supports`.
* Directional evidence statistically significant in the OPPOSITE sign of direction: verdict = `opposes`.
* Otherwise (|mean| < 0.01 OR p > 0.05 OR days < 100): verdict = `insufficient`. **A null or statistically insignificant result is NEVER `opposes`** — absence of support is not falsification. A tiny wrong-sign mean with p = 0.99 is `insufficient`, not `opposes`.
* `unidentifiable` is only for cases where statistics cannot be computed at all.

Negative evidence is valid when it is *statistically significant in the opposite direction* — not when an effect merely fails to appear. Report a precise null honestly as `insufficient` and state what sample size would be needed to resolve it.

**Verify before finishing (both must print OK):**

    python /checks/trials_reconcile.py
    python /checks/verdict_check.py
