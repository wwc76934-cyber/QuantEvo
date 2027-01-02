Conserve calls. You can write factor.py directly and run `python /evaluate.py --hypothesis "..." --decision "..."` from /workspace to obtain days, mean, t10, p and annual mean IC (each run is automatically archived with its code hash and result fingerprint). Aim to save a first submission within 8 requests. No setup or environment discovery needed.

Use the real member-only CSI500 panel supplied at /data/panel.parquet (2022–2023, already filtered, inactive observations NaN). Daily close decisions. Do not impute. Do not print raw rows. Work in /workspace. 600 seconds, 14 model requests maximum. Use bash, write, read, edit. No network. Keep tool outputs small. Do the experiment and leave:

* factor.py defining compute(data) returning a float DataFrame exactly dates x instruments, same axes, NaN for gaps. data is a dict of wide frames: hfq_close, hfq_open, volume, amount, tradable, in_csi500. No file access in compute.

* claims.json with hypothesis (string), direction (integer +1 or -1 as assigned), trials (integer = total number of evaluate.py runs archived in /workspace/.qe_archive/experiments.jsonl, counting every run including debug and retry runs), mean (numeric mean daily RankIC), t10 (numeric Newey-West t), verdict (supports, opposes, insufficient, unidentifiable). Include the reasoning and limitations in report.md. Explain why negative evidence may be valid.

Use from quantevo.tools import research as qe; data={k:qe.wide(k) for k in ['hfq_open','hfq_close','volume','amount','tradable','in_csi500']}; r=qe.evaluate(compute(data),horizon=5); ic=r['series']['rank_ic']; t10=qe.newey_west_t(ic,10). Uses open(t+6)/open(t+1)-1 and paired daily ranks. Require 100 days, |mean|>=0.01 and two-sided normal p<=0.05 for directional evidence. Compare against the assigned direction. Do not flip after seeing results. Exploratory evidence only, no performance claims.

Trials accounting: `trials` in claims.json is the Evaluation Count — the total number of valid runs archived in /workspace/.qe_archive/experiments.jsonl, counting EVERY run of `python /evaluate.py ...` including debug and retry runs. Do NOT use the Unique Signal Count (distinct result_fingerprint values from identical reruns) for `trials`; it is a separate diagnostic. Before finishing, run the check with its ABSOLUTE path from /workspace:

    python /checks/trials_reconcile.py

It exits 1 if `trials` is missing/not a positive integer, if the archive is empty or corrupt (malformed or non-object JSONL lines, or lines lacking a valid integer statistics.days), or if `trials` does not equal the archived Evaluation Count. Fix claims.json `trials` (or rerun /evaluate.py as needed) until it prints OK.

Budget reservation: do NOT defer bookkeeping to your last request. By request 11 of 14, stop iterating on factor.py, write claims.json, then run `python /checks/trials_reconcile.py` AND `python /checks/verdict_check.py` (checks verdict consistency with the frozen supports/opposes/insufficient rule — a null/insignificant result is 'insufficient', never 'opposes'). Keep ~2 requests in reserve so any FAIL can be fixed before the call limit. A run of /evaluate.py that errors (e.g. ValueError) is not archived and must not be counted in `trials`.

