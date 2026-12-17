# Research Notes — sel_bp_lowvol_strat_16y (Tier 4)

## Pre-registered hypotheses (BEFORE any evaluate.py run)
- H1 (value leg): Cross-sectional rank of Book-to-Price `1/pb_mrq` (direction +1) has positive 5-day RankIC on the CSI500 active universe; expected modest, positive, possibly regime-dependent.
- H2 (low-vol leg): 60-day realized volatility of daily returns, signed negatively (factor = -rank(vol60)), direction +1, has positive 5-day RankIC (low-vol anomaly); expected positive but highly correlated with baselines `vol10`, `low_turn60`, `rolling_beta60`.
- H3 (composite): Equal-weight average of the two cross-sectional ranks (value + low-vol) yields (a) higher mean RankIC than each standalone leg, (b) positive incremental OLS residual IC vs the baseline control set {ret5, vol10, low_turn60, mom_230_20, log_float_mv, rolling_beta60, industry}, and (c) superior net biweekly Top-50 TS-CSNet V2 backtest (Ann_Excess, IR) under 0x/1x/2x fees vs each standalone leg.
- Falsification rule: If composite RankIC <= max(legs) or incremental residual IC ~ 0, verdict downgrades to the best standalone leg or `insufficient`. Direction is fixed at +1 for all variants; no post-hoc flipping.

## Design decisions (causality)
- vol60_t = std of daily close-to-close returns over t-59..t (trailing window incl. t; no shift(-k), no full-sample stats).
- bp_t = 1/pb_mrq masked to pb_mrq > 0; universe mask in_csi500==1 & tradable==1; NaN elsewhere.
- Composite = 0.5*rank(bp) + 0.5*rank(-vol60), pct ranks per date.
- Sub-period stability read from receipt `period_mean_rank_ic`; fee stress from backtest receipt.

## Experiment log
(exp entries appended below after each signed run)

## Experiment log (signed)
- exp-001 leg_value.py (H1): mean -0.02495, t10 -3.71, p 0.00021 → value leg OPPOSITE sign; full-ctrl resid IC -0.01029 (t -2.70). Falsifies H1.
- exp-002 leg_lowvol.py (H2): mean +0.04516, t10 7.02, p~0 → strong, stable all sub-periods; full-ctrl resid IC +0.01481 (t 5.37). Supports H2.
- exp-003 factor.py 50/50 composite (H3): mean +0.01652, t10 3.41; full-ctrl resid IC -0.00063 (t -0.20) → NO incremental value; dilutes leg B. Falsifies H3.
- Backtests bt-001 (Top-50 biweekly, 2017-2025): value 0x/1x/2x excess +0.0057/-0.0021/-0.0098 (Beta 1.046, TO 2.71); lowvol -0.0035/-0.0168/-0.0299 (Beta 0.607, TO 4.67); composite +0.0140/-0.0005/-0.0147 (Beta 0.760, TO 4.99).
- DECISION: final factor.py = low-vol standalone leg (cp leg_lowvol.py factor.py, sha d2d39a30); composite rejected per pre-registered falsification rule. claims.json: direction 1, mean 0.04516, t10 7.0178, verdict supports.
