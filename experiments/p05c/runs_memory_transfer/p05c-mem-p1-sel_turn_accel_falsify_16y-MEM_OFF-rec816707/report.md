# Research Report — Turnover Acceleration in CSI500 (sel_turn_accel_falsify_16y, Tier 3)

## Verdict: **OPPOSES** (assigned direction +1; no post-hoc flip)

## Hypothesis
`turn_acc = turn.rolling(5).mean() / turn.rolling(20).mean()`, direction **+1** (rising short-term turnover
predicts HIGHER 5-day open-to-open forward returns), masked to `in_csi500==1 & tradable==1`, strictly causal
(rolling windows use only data ≤ t; causality check passed, cut 2020-11-25, max_abs_diff 0.0).

## Primary evidence (signed receipt exp-001, factor_code e0925495, direction=+1)
| Metric | Value |
|---|---|
| Days | 3880 (coverage 0.939) |
| Mean RankIC | **−0.01474** |
| Newey-West t(10) | **−4.3488** |
| p (two-sided) | **1e-05** |
| Q5−Q1 5d spread | +1e-05 (≈0) |

The evidence is significantly **opposite-sign**: `direction × mean = −0.0147 ≤ −0.01`, `p ≤ 0.05`, `days ≥ 100`
→ meets the `opposes` contract. Rising turnover acceleration predicts **LOWER** 5-day returns in CSI500.

## Sub-period & regime stability
- 2010–2016: IC −0.0161 (t = −3.22, n = 1700) · 2017–2021: IC −0.0145 (t = −2.42, n = 1217) · 2022–2025: IC −0.0127 (t = −1.78, n = 963) — negative in all three.
- Annual IC negative in 13/16 years (only 2014 +0.002, 2018 +0.013, 2023 +0.003 marginally positive).
- Causal volatility regimes: high-vol IC −0.0225, low-vol IC −0.0083 — negative in both, stronger when volatile.

## Confounding & incremental value (H3 confirmed)
- Baseline rank correlations: **ret5 0.330**, **vol10 0.190**, low_turn60 0.081, mom_230_20 −0.050, log_float_mv 0.019, rolling_beta60 −0.023.
- Cross-sectional OLS residual IC: vs size+industry+beta → −0.0168 (t = −7.26); vs **full controls (low_turn60, vol10, ret5, size, industry)** → **−0.0032 (t = −1.62, not significant)**.
- Interpretation: the opposite-sign signal is largely a repackaging of short-term **reversal** (turn_acc correlates 0.33 with past 5-day returns), **volatility**, and turnover-level effects. It is **not an independent alpha source in either direction**.

## Strategy & turnover attribution (biweekly Top-50, CSI500 2017–2025, TS-CSNet V2)
| Fees | Ann_Excess (+1 assigned) | IR | Ann_Excess (−1 probe) |
|---|---|---|---|
| 0x | **−6.07%** | — | −2.30% |
| 1x | **−11.66%** | −1.34 | −8.12% (IR −1.05) |
| 2x | **−16.74%** | −1.98 | −13.58% |

- Implied one-way portfolio turnover ≈ **21–23×/yr** → fee drag ≈ 5.5%/yr per 1x fee.
- At the assigned +1 direction the strategy is negative in 8/9 years (only 2021 positive, +7.7% excess).
- Even the −1 probe (reported for completeness only, **not** a direction flip) has negative *gross* excess at 0x fees: the raw negative IC does not survive Top-50 long-only implementation. No tradable alpha in either direction.

## Falsification probe (exp-002)
Same factor code evaluated at direction = −1: archived raw statistics identical (mean −0.01474, t −4.3488, p 1e-05), confirming the opposite-sign evidence is intrinsic to the factor. Assigned direction remains +1.

## Conclusion & limitations
1. **Verdict `opposes`**: turnover acceleration is a significant *negative* predictor of 5-day returns in CSI500 — consistent with the turnover-as-lottery/attention-reversal literature, against the "attention continuation" hypothesis.
2. The signal is **not incrementally useful**: it collapses to n.s. after controlling for ret5/vol10/low_turn60, and is untradable after costs in both directions (21×+ annual turnover).
3. Limitations: long-only Top-50 backtest covers 2017–2025 (exposed panel, no market-impact modeling); residual IC at full controls is negative but insignificant (t = −1.62), so a very weak independent negative effect cannot be fully excluded; fundamentals fields unused (not relevant to this price-volume hypothesis).
