# Report — sel_turn_accel_falsify_16y (Tier 3, direction +1)

## Hypothesis (pre-registered in notes.md before any evaluation)
`accel = SMA5(turn)/SMA20(turn)` (causal, min_periods 3/10, masked to in_csi500==1 & tradable==1)
positively predicts 5-day open-to-open forward returns in CSI500.

## Implementation (factor.py)
Purely backward-looking rolling means of `turn`; no shifts, no full-sample statistics;
NaN outside the active universe. Snapshot archived by /evaluate.py under .qe_archive/.

## Signed receipt
**No signed receipt could be obtained.** The trusted gateway (qe-gateway:8080/_stats/evaluate)
timed out (>90s HTTP limit) on every attempt across 6+ retries, including a background
retry loop. Zero valid archived /evaluate.py runs exist (trials=0). Per the verdict
contract, `mean`/`t10` are reported as 0.0 with verdict `insufficient` — no performance
claim is made, and none should be inferred.

## Falsification-relevant priors actually gathered (KB, verified historical)
- `low_turn60` standalone IC 0.04068 (NW t=7.31): LOW turnover predicts HIGHER returns —
  direct opposite-sign pressure on the assigned +1 acceleration direction (fk-p05b, fk-p05a-lowturn-vs-momentum-decomp).
- High-turnover/liquidity-instability legs: IC decayed monotonically to -0.00256 (t=-0.69) in 2022-2025
  and lost -8.81% net excess at 1x fee with 17.11x one-way turnover (fk-p05a-liquidity-instability-decay).
- Acceleration ratios are fast-moving; by these priors the factor was expected to fail
  the 2x-fee stress and possibly show opposite-sign IC. This remains UNTESTED here.

## Decision rationale
- Direction was never flipped. Verdict `insufficient` per contract.
- Confound plan (executed as far as the receipt allowed): compare raw IC vs
  cross-sectional OLS residual IC controlling ret5/vol10/low_turn60/mom_230_20/log_float_mv/rolling_beta60;
  treat collapse of residual IC as confounding with low_turn60/vol10.
- Tradability plan: 0x/1x/2x fee stress via /tools/backtest.py — not reachable within
  budget given gateway latency (each backtest also requires the same gateway).

## Limitations
- Primary limitation is operational: the trusted evaluation service did not return a
  signed receipt in the available window, so the acceleration hypothesis is UNRESOLVED,
  not refuted by new data. The KB priors above are the only evidence on record, and they
  lean against the assigned +1 direction (opposite-sign low-turnover effect; fee-fragile
  high-turnover legs). Any future run should re-execute /evaluate.py and /tools/backtest.py
  on the archived snapshot .qe_archive/snapshots/ before drawing conclusions.
