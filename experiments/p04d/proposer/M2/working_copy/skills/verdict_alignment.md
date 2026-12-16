# Verdict Alignment: A Null Is `insufficient`, Never `opposes`

The frozen decision rule (do not invent your own, do not collapse it to two outcomes):

* Directional evidence requires ALL of: days >= 100, |mean| >= 0.01, and two-sided p <= 0.05 (equivalently |t10| >= 1.96).
* Directional evidence whose sign matches `direction` (+1 -> mean > 0, -1 -> mean < 0) gives verdict = `supports`.
* Directional evidence that is statistically significant in the OPPOSITE sign gives verdict = `opposes`.
* Anything else — |mean| < 0.01, or p > 0.05, or days < 100 — is verdict = `insufficient`.

A near-zero, insignificant result (e.g. mean=+0.00013, t=+0.015, p=0.99) is NOT falsification. `opposes` requires statistically significant opposite-sign evidence; a null is absence of support, so it is `insufficient`. Never convert a null into a decisive verdict to make the report feel conclusive.

After writing claims.json, run the helper check (absolute path):

    python /checks/verdict_check.py

It recomputes the verdict from your stored mean, t10, direction and archived days, and exits 1 if your verdict string disagrees with your own statistics. Fix the verdict (not the statistics) until it prints OK.