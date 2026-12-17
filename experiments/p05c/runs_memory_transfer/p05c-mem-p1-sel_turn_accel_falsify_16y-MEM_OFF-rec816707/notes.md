# Research Notes — sel_turn_accel_falsify_16y (Tier 3, Active Falsification)

## Task
Test whether positive short-term **turnover acceleration** delivers positive tradable alpha in CSI500.
- Factor: `turn_acc = turn.rolling(5).mean() / turn.rolling(20).mean()`
- Assigned direction: **+1** (rising turnover predicts HIGHER 5-day forward returns). Never flip post-hoc.
- Panel: real_16y, 2009-01-05 → 2025-12-31, 4130 days, 1681 stocks. Label: 5-day open-to-open fwd return.

## Pre-registered hypotheses (written BEFORE any /evaluate.py run)
- **H1 (primary)**: `turn_acc` (ma5/ma20 of daily turnover rate), masked to `in_csi500==1 & tradable==1`,
  has positive cross-sectional RankIC vs 5-day fwd return. Literature is ambiguous: turnover level is a
  classic *negative* predictor (lottery/attention), but short-term *acceleration* can proxy attention spikes
  that continue short-term. This is exactly the tension we must falsify honestly.
- **H2 (opposite-sign check)**: if raw sign is negative & significant, verdict must be `opposes` (direction
  stays +1); if mixed/insignificant → `insufficient`.
- **H3 (confounding)**: `turn_acc` likely correlates with `low_turn60` (turnover level) and `vol10`
  (volatile stocks turn over more). Test: (a) receipt baseline correlations; (b) receipt cross-sectional
  OLS residual IC (controls ret5, vol10, low_turn60, mom_230_20, log_float_mv, industry, beta60);
  (c) if residual IC collapses → alpha is confounded, say so.
- **H4 (tradability)**: run /tools/backtest.py (biweekly Top-50) and inspect 0x/1x/2x fee stress. A
  high-turnover-acceleration factor implies high portfolio turnover → fee drag may erase gross alpha.

## Experimental log
- **exp-001** (e0925495, direction=+1): PRIMARY `turn_acc = ma5(turn)/ma20(turn)`, min_periods=(5,20), inf→NaN, universe-masked.
  - RankIC = **-0.01474**, NW t(10) = **-4.3488**, p = 1e-05, days = 3880, coverage 0.939.
  - Sub-periods ALL negative: 2010-16 -0.0161 (t=-3.22), 2017-21 -0.0145 (t=-2.42), 2022-25 -0.0127 (t=-1.78).
  - Annual IC negative in 13/16 years (only 2014/2018/2023 marginally positive).
  - Causal regimes: high-vol IC -0.0225, low-vol IC -0.0083 (negative in both).
  - Baseline rank corrs: ret5 **0.330**, vol10 **0.190**, low_turn60 0.081, mom_230_20 -0.050, log_float_mv 0.019, beta60 -0.023.
  - Incremental OLS: resid(size,ind,beta) IC -0.0168 (t=-7.26); **resid full ctrl (low_turn60,vol10,ret5,size,ind) IC -0.00322, t=-1.62 → n.s.**
  - Implied biweekly Top-50 turnover: 23.0x/yr; daily rank autocorr 0.919.
  - Causality check PASSED (cut 2020-11-25, max_abs_diff 0.0).
- **exp-002** (same code, direction=-1 FALSIFY PROBE, NOT a flip): archived raw statistics identical (mean -0.01474, t -4.3488, p 1e-05) — confirms the opposite-sign evidence is a property of the factor, not of the direction flag. Assigned direction remains +1.
- **bt-001** (direction=+1, assigned, biweekly Top-50 CSI500 2017-2025): Ann_Excess **0x = -6.07%**, **1x = -11.66%** (IR -1.34), **2x = -16.74%** (IR -1.98); Ann_OneWay_Turnover 21.2x; negative excess in 8/9 years (only 2021 +7.7%).
- **bt-002** (direction=-1, probe only): Ann_Excess 0x = -2.30%, 1x = -8.12% (IR -1.05), 2x = -13.58%; turnover 21.3x. Even the flipped sign is NOT tradable — gross excess already negative at 0x fees.

## Decision rationale
1. H1 (positive alpha from rising turnover) is **refuted**: raw IC is significantly NEGATIVE (direction×mean = -0.0147 ≤ -0.01, p = 1e-5), consistent across all 3 sub-periods and 13/16 years → verdict **opposes** (direction stays +1; no post-hoc flip).
2. H3 (confounding) CONFIRMED: correlation with ret5 (0.33) and vol10 (0.19); after full controls the residual IC collapses to -0.0032 (t=-1.62, n.s.). The opposite-sign signal is largely a repackaging of short-term reversal + volatility + turnover-level effects, not an independent mechanism.
3. H4 (tradability) REFUTED in both directions: at assigned +1 the strategy loses -6.1% ann excess even with 0x fees; fee drag ≈ 5.5%/yr per 1x fee at 21x annual turnover. The -1 probe also loses gross (-2.3% at 0x). No tradable alpha either way.
4. Final factor.py = primary exp-001 implementation; claims.json mean/t10 match exp-001 signed receipt exactly.
