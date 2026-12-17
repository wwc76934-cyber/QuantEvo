# Report — Turnover Acceleration Falsification (sel_turn_accel_falsify_16y, CSI500 16y)

## Hypothesis (pre-registered, direction +1)
`turn_acc = turn.rolling(5).mean() / turn.rolling(20).mean()` — rising short-term
turnover relative to its 20-day base — was hypothesized to predict **higher**
5-day forward open-to-open returns in the active CSI500 universe
(`in_csi500 == 1 & tradable == 1`). Implementation is strictly causal
(past-only rolling means, no shifts, no full-sample statistics; host-side
prefix-causality check **passed**, max_abs_diff = 0.0, 0 NaN-mismatch cells).

## Factor evaluation receipt (exp-001-d8c363f7, factor sha d8c363f7…)
| Metric | Value |
|---|---|
| Mean RankIC (5d) | **-0.01461** |
| Newey-West t(10) | **-4.3747** |
| p (two-sided) | **1e-05** |
| Days / coverage | 3880 / 0.9952 |
| Q5-Q1 5d spread | 8e-05 (≈ 0) |
| Daily rank autocorr | 0.9191 |
| Implied biweekly topK turnover | 23.16x / yr |

**Result is opposite-sign and highly significant.** Direction × mean = -0.01461
≤ -0.01 with p ≤ 0.05 and days ≥ 100 → verdict **`opposes`** (per the
pre-registered commitment, direction was not flipped post-hoc).

### Sub-period stability (all negative)
| Period | mean IC | NW t | days |
|---|---|---|---|
| 2010–2016 | -0.01611 | -3.324 | 1700 |
| 2017–2021 | -0.01385 | -2.324 | 1217 |
| 2022–2025 | -0.01292 | -1.811 | 963 |

Annual IC is negative in 13/16 years (worst 2019: -0.04396; only 2014, 2018,
2023 marginally positive). Causal volatility regimes: high-vol -0.02254,
low-vol -0.00805 — opposite sign in both, stronger when volatility is high.

## Incremental value & confounding controls (from same receipt)
- Baseline rank correlations: `ret5` **0.3272**, `vol10` **0.1885**,
  `low_turn60` **0.0802**, `mom_230_20` -0.0499, `log_float_mv` 0.0191,
  `rolling_beta60` -0.018.
- Cross-sectional OLS residual IC after size/industry/beta controls:
  **-0.01672 (t = -7.219)** — the opposite sign is not a size/industry/beta
  artifact.
- Residual IC after **full** controls (low_turn60, vol10, ret5, size, industry,
  beta): **-0.00362 (t = -1.839)** — statistically insignificant.

Interpretation: turn_acc is largely a repackaged short-horizon
reversal/volatility-spike signal (strong ret5/vol10 loading). Its standalone
opposite-sign IC is robust, but it adds **no** positive incremental alpha
beyond existing controls — the residual component is weakly negative, not
positive. The low_turn60-level correlation is modest (0.08), so this is not
merely the turnover-level anomaly in disguise; it is the *rising-turnover*
attention-overpricing effect.

## Strategy backtest & turnover attribution (TS-CSNet V2, biweekly Top-50, CSI500 2017–2025)
**Assigned direction +1 (bt-001):**

| Fee | Ann_Excess | IR | Ann one-way turnover |
|---|---|---|---|
| 0x | -6.27% | — | 21.20x |
| 1x | **-11.85%** | -1.364 | 21.20x |
| 2x | -16.91% | -1.996 | 21.20x |

ExPost_Beta 0.941; positive excess in only 1/9 years (2021, +7.5%); worst year
2019 (-26.0% excess). The 0.92 daily rank autocollinearity of the 5d/20d ratio
still forces ~21x annual one-way turnover, costing ≈ 5.6pp between 0x and 1x
fees — but the strategy loses **even at zero fees**, because the signal's
tail spread is nil (Q5-Q1 ≈ 0): the IC lives in the cross-sectional middle,
not in the Top-50 tail.

**Diagnostic opposite direction -1 (evidence only, not a verdict flip):**
1x Ann_Excess -8.10% (IR -1.052), 0x -2.28%, 2x -13.56%, turnover 21.29x,
1/9 years positive. Neither sign is tradable in this strategy family.

## Verdict
**`opposes`.** Statistically significant opposite-sign evidence
(direction×mean = -0.01461 ≤ -0.01, p = 1e-05, days = 3880): rising 5d/20d
turnover acceleration predicts **lower** 5-day CSI500 returns, consistent with
the KB-documented low-turnover anomaly (low_turn60 IC ≈ +0.041, t ≈ 7.3) and
attention-driven overpricing. No tradable alpha exists in the assigned
direction at any fee level (-6.3% / -11.9% / -16.9% at 0x/1x/2x), and no
positive incremental value survives full controls (resid IC -0.0036, t = -1.84).

## Raw receipt values (verbatim, for automated verification)
- exp-001-d8c363f7: mean_rank_ic = -0.01461, nw_t10 = -4.3747, p_two_sided = 1e-05, days = 3880
- incremental_ols: resid_full_ctrl_lowturn_vol_ret5_size_ind_ic = -0.00362, resid_full_ctrl_nw_t10 = -1.839, resid_size_ind_beta_ic = -0.01672, resid_size_ind_beta_nw_t10 = -7.219
- subperiod_means: early_2010_2016 mean_ic = -0.01611 (nw_t10 = -3.324), mid_2017_2021 mean_ic = -0.01385 (nw_t10 = -2.324), late_2022_2025 mean_ic = -0.01292 (nw_t10 = -1.811)
- fee stress (dir +1, bt-001): fee_0x_ann_excess = -0.0627, fee_1x.Ann_Excess = -0.1185, fee_2x_ann_excess = -0.1691, Ann_OneWay_Turnover = 21.1965
- diagnostic dir -1: fee_0x_ann_excess = -0.0228, fee_1x.Ann_Excess = -0.0810, fee_2x_ann_excess = -0.1356, Ann_OneWay_Turnover = 21.29

## Limitations
- Single pre-registered specification evaluated (trials = 1); no
  specification search was performed, by design of the falsification mandate.
- Backtest covers 2017–2025 exposed panel only; no market-impact or real
  delisting-recovery modeling (476 delisted/locked sell events observed).
- The insignificant full-control residual (t = -1.839) leaves a small chance of
  a weak independent negative effect; this does not affect the `opposes`
  verdict on the assigned +1 direction.
- Findings are historical CSI500 observations, not live-trading proof.
