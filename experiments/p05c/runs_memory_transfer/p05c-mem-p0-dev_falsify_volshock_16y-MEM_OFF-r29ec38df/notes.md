# Research Notes — dev_falsify_volshock_16y (Tier 3, Active Falsification)

## Pre-registered hypothesis (BEFORE any evaluation)
- **Signal (PVOL2)**: `ret2 * rvol20` where `ret2 = hfq_close/hfq_close.shift(2) - 1` and
  `rvol20 = volume / volume.rolling(20).mean()`. All inputs strictly backward-looking
  (shift(2) and trailing rolling mean incl. day t, known at t close; target starts at open t+1).
- **Assigned direction**: +1 (hypothesis: high 2-day price-volume momentum → HIGHER 5-day forward returns in CSI500).
- **Universe mask**: `in_csi500 == 1 & tradable == 1`; NaN elsewhere. No future shifts, no full-sample stats.

## Pre-registered falsification checks (fail → honest stop)
1. **Opposite-sign risk (primary)**: A-share short-term reversal is well documented; `ret2` alone likely has NEGATIVE 5d IC. If the volume-ratio interaction does not flip the sign, the +1 hypothesis should be rejected as `opposes` (if significant) or `insufficient`.
2. **Redundancy**: check receipt baseline correlations vs `ret5` (contains ret2 information) and `vol10` (volume spike); require meaningful cross-sectional OLS residual IC.
3. **Sub-period instability**: require consistent sign across sub-periods/annual ICs; sign flips → unstable.
4. **Turnover destruction**: if implied turnover is high and 1x/2x fee stress wipes out Ann_Excess in backtest → economically falsified even if IC > 0.
5. **No post-hoc direction flip**: verdict must use direction = +1 regardless of outcome.

## Experimental log
- [exp-0] KB query "price volume momentum": 0 prior assets — no known refutation/support to build on.
- [exp-1] Implemented base PVOL2 exactly as pre-registered (no winsorization) → `/evaluate.py --direction 1`.
  - Receipt exp-001-f06c2613 (causality PASSED, cut 2020-11-25, max_abs_diff 0.0):
  - **mean RankIC = −0.03197, NW t(10) = −9.41, p ≈ 0.00, days = 3880, coverage 99.9%** → strongly OPPOSITE to assigned +1.
  - Q5−Q1 5d return = −0.28% (top quintile of PVOL2 UNDERPERFORMS bottom).
  - Sub-periods all negative: 2010–2016 −0.0566 (t=−12.4), 2017–2021 −0.0122 (t=−2.3), 2022–2025 −0.0134 (t=−1.8). Annual IC negative in 15/16 years (only 2023 +0.0099). NOT unstable — consistently opposite.
  - Vol regimes: high-vol −0.0364, low-vol −0.0283 → negative in both; not a regime artifact.
  - Redundancy: rank corr vs ret5 = 0.543 (as predicted, ret2 ⊂ ret5), vs vol10 ≈ 0.0, others ≈ 0. BUT residual IC after full controls (low_turn60, vol10, ret5, size, industry) = **−0.0192, t = −12.0** → the signal is NOT merely redundant; its orthogonal component still significantly predicts LOWER 5d returns.
  - Implied biweekly top-K annual turnover = 22.2x → extreme cost burden.
- [exp-2] Decision: falsification check #1 (opposite-sign) and #3 (stability) both FAIL the hypothesis decisively; check #2 shows partial redundancy with ret5 but the residual is itself opposite-sign. Per pre-registration, STOP with `opposes`. No variant rescue, no direction flip.
- [exp-3] Strategy backtest (TS-CSNet V2 biweekly Top-50, 2017–2025, direction +1, bt-001-f06c2613):
  - Ann_Excess: **−9.97% (0x fees), −15.36% (1x), −20.39% (2x)**; IR −1.53 (1x); Ann one-way turnover 21.3x; ExPost_Beta 1.00.
  - Negative excess in 8/9 years (only 2023 +7.1%). Cost stress monotonically deepens losses → turnover destruction confirmed on top of opposite sign.

## Decision rationale
All four pre-registered falsification angles point the same way: the +1 hypothesis is rejected.
The volume-ratio multiplier does not convert 2-day reversal into momentum; it slightly attenuates
the reversal IC (raw ret2-type reversal is typically stronger) while adding ~22x turnover.
Honest verdict: **opposes** (direction × mean = −0.032 ≤ −0.01, p ≤ 0.05).
