# Report — Liquidity Instability Factor (LIQINST)

## Hypothesis (recorded in notes.md before any evaluation)
Higher instability of trading liquidity — measured as the trailing 20-day
standard deviation of daily log changes in dollar volume (`amount`) —
indicates greater uncertainty about the marginal trader (informed vs. noise
flow) and more transient, non-fundamental order flow. Market participants
demand a premium / widen spreads for this, so high liquidity instability
should predict LOWER five-day forward returns. Assigned direction: **-1**.
Falsifier (pre-registered): a statistically significant POSITIVE mean RankIC
(p <= 0.05, |mean| >= 0.01, days >= 100).

## Factor definition
`LIQINST(t,i) = std over trailing 20 days (min_periods=12) of
[log(amount_t) - log(amount_{t-1})]`, per instrument, NaN where amount is
missing or non-positive. No imputation, no file access in `compute`.

## Results (trusted CLI, run exp-001)
| metric | value |
|---|---|
| days | 466 |
| mean daily RankIC | **-0.02121** |
| Newey-West t (lag 10) | -2.9662 |
| two-sided p | 0.00301 |
| annual mean IC | 2022: -0.0313, 2023: -0.0114 |
| regime split | high-vol days (229): -0.0289; low-vol days (229): -0.0131 |

## Verdict: supports
Per the mechanical decision table: days=466 >= 100, |mean|=0.02121 >= 0.01,
p=0.00301 <= 0.05, and sign(mean) = -1 = assigned direction. No post-hoc sign
flip was applied; the hypothesis and falsifier were recorded before the first
evaluation.

## Stability across years and regimes
- Both years independently negative (2022: -0.0313, 2023: -0.0114), though
  the signal is weaker in 2023.
- Both volatility regimes negative (high-vol -0.0289, low-vol -0.0131);
  the effect is stronger in turbulent markets, consistent with the
  adverse-selection narrative (liquidity instability matters more when
  uncertainty is already elevated).

## Incremental value vs. basic volatility / reversal (run exp-002)
The raw factor correlates with basic baselines (rank corr: vol10 = 0.335,
ret5 = 0.091). A supplementary run evaluated the factor residualized
cross-sectionally each day on vol10 and ret5 ranks: mean RankIC = -0.00109,
t10 = -0.139, p = 0.89 — i.e., **no significant incremental predictive value**
once basic short-horizon volatility and reversal are accounted for. The
directional hypothesis is supported by the raw factor, but its predictive
power largely overlaps with well-known volatility/reversal effects. Honest
conclusion: supported directionally, weak as an independent signal.

## Extreme signals and the economic narrative
The CLI's top-decile quadrant profile for the raw factor shows the most
liquidity-unstable stocks dominated by "price_up_vol_up" cells (34.4%) with
only 14.7% "price_down_vol_up" — extreme instability frequently accompanies
speculative volume-driven run-ups, which then mean-revert over the following
five days (consistent with the negative IC and the transient-flow narrative).
Note the quintile spread Q5-Q1 is small (-0.00013 per 5d), so the effect is a
rank-order tilt rather than a large decile spread.

## Limitations
- Exploratory evidence only; no performance claims. Single market (CSI500
  members), 2022–2023, one horizon (5d), one parameterization (20d window).
- The residualized check suggests the signal is not independent of
  volatility/reversal; a stricter test would use regression-adjusted
  portfolio sorts and transaction-cost-aware liquidity filters.
- Multiple-testing caveat: 2 archived runs; the second (residual) was
  pre-declared as a supplementary incremental-value check, not a sign probe.

## Why negative evidence may be valid
Had the residualized factor shown a significant POSITIVE IC, that would have
falsified the pre-registered direction (opposes). Conversely, a precise null
(e.g., mean near 0 with p > 0.05) is a valid `insufficient` outcome: absence
of support is informative — it tells us liquidity instability carries no
predictive content beyond noise, without asserting the opposite. Falsification
requires significant opposite-sign evidence, not merely a weak or zero effect,
so honestly reported nulls are scoreable, reproducible results rather than
failures.
