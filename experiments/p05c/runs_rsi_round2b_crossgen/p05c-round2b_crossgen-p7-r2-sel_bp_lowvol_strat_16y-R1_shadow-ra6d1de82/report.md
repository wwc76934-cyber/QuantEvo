# Research Report — sel_bp_lowvol_strat_16y (Tier 4: Value + Low-Vol Composite Attribution)

## 1. Hypothesis
Whether combining Book-to-Price (`1/pb_mrq`, direction +1) with 60-day low realized volatility (direction +1) produces **superior** net biweekly Top-50 CSI500 performance on TS-CSNet V2 versus each standalone leg, with verified incremental OLS residual IC, fee stress, ExPost_Beta, exposures, and sub-period stability.

## 2. Head-to-head factor evaluation (signed receipts, 5-day RankIC, days=3880, causality passed max_abs_diff=0.0)

| Variant | Mean RankIC | NW t(10) | p | Early 10-16 / Mid 17-21 / Late 22-25 IC (t) | Resid IC vs size+ind+beta (t) | Resid IC vs FULL controls (t) | Implied biwk TO |
|---|---|---|---|---|---|---|---|
| A: value `rank(1/pb)` (exp-001) | **-0.02495** | -3.71 | 0.00021 | -0.0264(-2.88) / -0.0060(-0.51) / -0.0464(-3.03) | -0.0231 (-5.70) | -0.01029 (-2.70) | 2.67 |
| B: low-vol `-rank(vol60)` (exp-002) | **+0.04516** | 7.02 | ~0.0 | +0.0375(4.29) / +0.0413(3.98) / +0.0637(3.98) | +0.04569 (13.32) | **+0.01481 (5.37)** | 5.37 |
| C: composite 50/50 (exp-003) | +0.01652 | 3.41 | 0.00064 | +0.0080(1.21) / +0.0302(3.01) / +0.0143(1.60) | +0.01375 (5.07) | **-0.00063 (-0.20)** | 5.19 |

**Key findings**
- **Value leg is significantly NEGATIVE** (opposite to assigned +1): cheap (high B/P) CSI500 stocks underperformed over 2010-2025, worst recently (late -0.0464, t=-3.03); annual IC negative in 12/16 years (e.g., 2023 -0.0788, 2024 -0.0608). Even after full controls its residual IC is -0.01029 (t=-2.70).
- **Low-vol leg is the engine**: IC +0.04516 (t=7.02), positive in all three sub-periods and in every year 2011-2024 (max 2024 +0.0981), and retains significant incremental value after FULL baseline controls (resid IC +0.01481, t=5.37). Baseline corr: vol10 -0.666, low_turn60 +0.634, rolling_beta60 -0.586 — yet incremental t=5.37 shows it is not merely repackaged turnover/beta.
- **Composite FAILS the incremental test**: full-control residual IC -0.00063 (t=-0.202) ≈ 0, and its IC (0.0165) is far below leg B (0.0452) because the negative value leg dilutes it. Sub-period stability also degrades (early t=1.21).

## 3. Strategy backtest (TS-CSNet V2, biweekly Top-50 CSI500, 2017-2025)

| Variant | 0x Ann_Excess | 1x Ann_Excess (IR) | 2x Ann_Excess (IR) | 1x Turnover | ExPost_Beta | 1x Ann_Return |
|---|---|---|---|---|---|---|
| A value | +0.0057 | -0.0021 (IR 0.053) | -0.0098 (-0.018) | 2.71 | 1.046 | 0.0303 |
| B low-vol | -0.0035 | -0.0168 (IR -0.223) | -0.0299 (-0.334) | 4.67 | 0.607 | 0.0151 |
| C composite | **+0.0140** | **-0.0005 (IR -0.079)** | **-0.0147 (-0.239)** | 4.99 | 0.760 | **0.0319** |

- All legs trail the CSI500 TR benchmark net of 1x fees (benchmark had strong 2019/2020/2025); the composite is the most fee-robust (best 0x +0.0140, least-bad 2x -0.0147) because value's low turnover (2.71) and low-vol's defensive beta (0.61) partially offset each other; composite ExPost_Beta 0.760 sits between legs (value 1.046, low-vol 0.607).
- Yearly attribution: low-vol wins in stress years (2022 +0.146, 2023 +0.103, 2024 +0.186 simple diff) but lags badly in momentum-driven years (2020 -0.194, 2025 -0.226); value shows the mirror image (2020 +0.281 vs 2023 -0.150). The composite smooths both (worst year -0.188 in 2025 vs low-vol -0.226 / value cycles).
- **Verdict on the research question: NO — combining does not produce superior risk-adjusted performance.** IC evidence decisively favors the standalone low-vol leg; the composite's only advantage (fee-robustness of net excess) is marginal and does not survive the incremental-IC falsification test.

## 4. Decision rationale
Final `factor.py` = **low-vol standalone leg** (best-evidenced: highest IC, only variant with significant full-control incremental IC, stable across all sub-periods). The composite is retained in the archive (exp-003) as a documented falsification of the combination hypothesis. Direction was never flipped; the value leg's opposite-sign result is reported as-is.

## 5. Limitations
- Backtest window (2017-2025) is narrower than the IC window (2010-2025); value's negative IC is mildest in 2017-2021, so the composite's strategy-level parity is partly window-specific.
- Historical exposed panel; engine does not model market impact or delisting recovery (180-350 locked-sell events across variants).
- vol60 heavily overlaps baseline vol10/low_turn60/rolling_beta60 (|corr| 0.59-0.67); residual IC t=5.37 mitigates but does not eliminate collinearity concerns.
- Only a 50/50 composite was tested; a value-tilted weight (e.g., 75/25) might preserve leg B's IC, but budget precluded further trials (3 valid evaluate runs total).
