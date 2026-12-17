# Research Report — Turnover Acceleration in CSI500 (sel_turn_accel_falsify_16y, Tier 3)

## Verdict: `opposes` (assigned direction +1 falsified; direction never flipped)

**Hypothesis (pre-registered):** Positive short-term turnover acceleration,
`accel = turn.rolling(5).mean() / turn.rolling(20).mean()`, predicts HIGHER 5-day
open-to-open forward returns in the CSI500 tradable universe (direction +1).

## Factor implementation (`factor.py`, sha a7c76554)
MA5(turn)/MA20(turn) with min_periods 3/10; inf→NaN; masked to
`in_csi500==1 & tradable==1`; strictly causal (rolling past-only windows, no
shifts, no full-sample statistics). Host causality check passed
(cut 2020-11-25, max_abs_diff 0.0, 0 NaN mismatches).

## Exact signed receipt (exp-001-a7c76554, real 16y panel, days=3880, coverage 99.5%)
| Metric | Value |
|---|---|
| Mean RankIC (direction +1) | **−0.01461** |
| Newey-West t(10) | **−4.3747** |
| p (two-sided) | **1e-05** |
| Q5−Q1 5d return | +0.00008 (≈ 0) |
| Daily / biweekly rank autocorr | 0.919 / −0.064 |
| Implied biweekly TopK ann. turnover | **23.16x** |

**Sub-period stability (all opposite sign):** 2010–16 −0.01611 (t=−3.32) ·
2017–21 −0.01385 (t=−2.32) · 2022–25 −0.01292 (t=−1.81). Annual IC negative in
12/16 years (worst 2019 −0.0440; only 2014/2017/2018/2023 mildly positive).
Volatility regimes: high-vol −0.02254, low-vol −0.00805 — opposite sign in both.

## Confound / incremental analysis
- Baseline rank correlations: **ret5 0.3272** (dominant — acceleration loads on
  short-term reversal), vol10 0.1885, low_turn60 0.0802, mom_230_20 −0.050,
  log_float_mv 0.019, rolling_beta60 −0.018.
- Residual IC after size+industry+beta controls: **−0.01672 (t=−7.22)** — the
  opposite-sign effect is robust to size/industry/beta.
- Residual IC after FULL controls (low_turn60 + vol10 + ret5 + size + industry):
  **−0.00362 (t=−1.84)** — most of the effect is explained by reversal,
  volatility and turnover-level confounds; only a marginal independent negative
  residue remains. Consistent with KB: low turnover *level* is the positive
  signal (low_turn60 IC ≈ +0.04), so rising turnover is its inverse.

## Strategy & turnover attribution (TS-CSNet V2 biweekly Top-50, 2017–2025)
| Fees | Dir +1 (assigned) | Dir −1 (diagnostic) |
|---|---|---|
| 0x | −6.27% | −2.28% |
| 1x | **−11.85%** (IR −1.36) | −8.10% (IR −1.05) |
| 2x | −16.91% (IR −2.00) | −13.56% (IR −1.77) |

One-way turnover ≈ 21.2x/yr both sides → fee drag ≈ 5.6% per 1x step. Assigned
direction loses in 8/9 years (worst 2019 −26.0% excess). The −1 run is a
falsification diagnostic only (no post-hoc flip): even the opposite sign is
**untradable** — the small controlled IC (−0.0036) cannot survive 21x turnover,
matching KB evidence that fast liquidity signals fail fee stress.

## Conclusion
Rising 5d-vs-20d turnover acceleration significantly predicts **LOWER** 5-day
returns in CSI500 (p=1e-05, stable across 16 years), is largely a
reversal/volatility/turnover-level confound, and yields no tradable alpha in
either direction after costs. Honest verdict: **`opposes`** for the assigned +1
direction.

## Limitations
- Historical exposed CSI500 panel; not a live out-of-sample test.
- Backtest does not model market impact or real delisting recovery (476
  delisted-lock events at direction +1).
- Full-control residual t=−1.84: a small independent negative effect cannot be
  excluded, but it is far too weak to monetize at this turnover.
- Fundamentals (PIT quarterly) unused — not relevant to this price-volume hypothesis.
