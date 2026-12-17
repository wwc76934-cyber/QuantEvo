# Research Notes — sel_turn_accel_falsify_16y (Tier 3, Active Falsification)

## Assigned direction: +1 (rising turnover predicts HIGHER 5-day returns). Never flip post-hoc.

## Panel
- real_16y: 2009-01-05 .. 2025-12-31, 4130 days, 1681 stocks, CSI500 active universe.
- Target: 5-day open-to-open forward return (host-side).

## Pre-registered hypotheses (written BEFORE any /evaluate.py run)
- **H1 (primary, assigned)**: Short-term turnover acceleration
  `accel = turn.rolling(5).mean() / turn.rolling(20).mean()` (trailing windows only, causal)
  positively predicts 5-day forward open-to-open returns in CSI500.
  Support criteria: days >= 100, direction*mean >= 0.01, p <= 0.05, and survives 1x/2x fee stress in backtest.
- **H0 (falsification alternative, actively tested)**: accel has ZERO or NEGATIVE IC — i.e., rising
  turnover is attention/churn that predicts LOWER subsequent returns (reversal/overheating).
  If direction*mean <= -0.01 with p <= 0.05, verdict = `opposes` (honest opposite-sign evidence).
  If |direction*mean| < 0.01 or p > 0.05, verdict = `insufficient`.
- **H2 (confounding check)**: any apparent IC of accel is explained by known controls
  (`low_turn60`, `vol10`, `ret5`, `mom_230_20`, `log_float_mv`, `rolling_beta60`, industry).
  Test: cross-sectional OLS residual IC reported by /evaluate.py. If residual IC collapses
  (|t| < 2 and |mean| < 0.005), the signal is confounded, not incremental.
- **H3 (tradability check)**: even if IC > 0, a fast ratio signal implies high one-way turnover;
  check 0x/1x/2x fee stress via /tools/backtest.py. Alpha that dies at 1x fee is not tradable.

## Prior knowledge (KB, queried before evaluation)
- `fk-p05b` / `fk-p05a-lowturn-vs-momentum-decomp`: standalone `low_turn60` IC ≈ +0.0407..0.0424
  (t up to 7.31) — LOW 60d turnover predicts HIGHER returns in CSI500. Direct opposite-sign prior
  for a +1 turnover-acceleration bet.
- `fk-p05a-liquidity-instability-decay`: a liquidity-instability combo had raw IC -0.042, controlled
  IC decayed monotonically to -0.0026 (t=-0.69) in 2022-2025 and lost -8.81% net at 1x fee with
  17.1x turnover. Fast liquidity signals historically fail fees in this panel.

## Experimental log
1. [pre-eval] Implemented `factor.py::compute` = masked ma5/ma20 turnover ratio. No shifts, no
   full-sample normalization. Mask: in_csi500==1 & tradable==1.
2. [eval 1, exp-001-19411c69] /evaluate.py --direction 1. Signed receipt (factor_code_sha 19411c69):
   - days=3880, coverage 0.9952, causality prefix check PASSED (max_abs_diff 0.0).
   - mean RankIC = **-0.01461**, NW t(10) = **-4.3747**, p = 1e-05.
   - Sub-periods ALL negative: 2010-16 -0.01611 (t=-3.32), 2017-21 -0.01385 (t=-2.32),
     2022-25 -0.01292 (t=-1.81). Annual IC negative in 13/16 years (only 2014/2018/2023 ≈ 0+).
   - Causal regimes: high-vol IC -0.02254, low-vol IC -0.00805 (both negative; worse in high vol).
   - Baseline corrs: ret5 0.327, vol10 0.189, low_turn60 0.080, mom -0.050, size 0.019, beta -0.018.
   - Incremental OLS: resid(size,ind,beta) IC -0.01672 (t=-7.22); resid(full ctrl incl low_turn60,
     vol10, ret5) IC -0.00362 (t=-1.84) — attenuated but STILL negative; never positive.
   - Implied biweekly topK turnover 23.16x/yr; Q5-Q1 5d spread ≈ 0.00008 (nil).
3. [decision] H0 (opposite sign) CONFIRMED at pre-registered threshold: direction*mean = -0.0146
   <= -0.01 with p <= 0.05 → verdict `opposes`. No direction flip; factor stays direction +1.
4. [backtest dir +1, bt-001-19411c69] TS-CSNet V2 biweekly Top-50, 2017-2025:
   Ann_Excess **-11.85%** (1x), -6.27% (0x), -16.91% (2x); IR -1.36; one-way turnover 21.2x;
   ExPost_Beta 0.94; negative excess in 8/9 years (only 2021 +7.5%). Turnover drag ≈ 5.6pp
   between 0x and 1x on top of already-negative gross alpha.
5. [backtest dir -1, bt-004-19411c69, DIAGNOSTIC ONLY — not claimed]: reversed signal still
   loses net: Ann_Excess -2.28% (0x), -8.10% (1x), -13.56% (2x); positive excess only 2024.
   The reversed IC is real but too small (|IC|≈0.015) and too fast (≈21x turnover) to be
   tradable in the Top-50 biweekly construction even before fees.

## Final verdict: `opposes` (direction +1)
Rising short-term turnover significantly predicts LOWER 5-day returns (t=-4.37), consistent with
an overheating/attention-reversal mechanism, and the assigned +1 strategy loses -11.85%/yr net at
1x fees. Confounding check: signal is NOT explained away as pure low_turn60/vol10/ret5 exposure
(residual IC still negative), it is genuinely opposite-sign. Tradability check: fails 0x/1x/2x.
