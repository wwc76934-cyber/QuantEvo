# Report: Trailing 15-Session Amihud Illiquidity vs. 5-Day Forward Returns

## Hypothesis
Higher trailing 15-session Amihud illiquidity predicts HIGHER 5-day forward returns.
Assigned direction: **+1**.

## Factor definition
- Daily illiquidity: `|hfq_close / hfq_close.shift(1) - 1| / amount`
- `amount == 0` treated as NaN (no imputation anywhere).
- Factor: arithmetic mean over a trailing 15-session window with `min_periods=15`,
  so a full 15-session window is required; any NaN inside the window (suspensions,
  missing amounts, the initial return) propagates to NaN.
- Output axes match the input wide frames exactly (dates x instruments), NaN for gaps.

## Evaluation setup
- Panel: member-only CSI500, /data/panel.parquet, 2022–2023 (484 dates x 729 instruments;
  tradable coverage 98.5% after 65d warmup). Inactive observations are already NaN.
- Metric: daily RankIC vs. 5-day forward return `open(t+6)/open(t+1)-1`, paired daily ranks;
  Newey-West t with 10 lags.
- Thresholds: >=100 valid days, |mean IC| >= 0.01, two-sided p <= 0.05.

## Results (exp-001-7c3565e5)
| Statistic | Value |
|---|---|
| Valid days | 463 |
| Mean daily RankIC | **+0.04874** |
| Newey-West t (10 lags) | 4.0966 |
| Two-sided p | ~4e-05 |
| Annual mean IC | 2022: +0.0525, 2023: +0.0451 |
| Q5–Q1 5d return spread | +0.41% |
| High/low vol regime IC | +0.0473 / +0.0492 |

All three directional-evidence criteria are met, and the sign is positive — the result
**supports** the assigned direction (+1). The effect is stable across both years and
across volatility regimes.

## Interpretation and caveats
- Magnitude: mean RankIC ~0.05 is moderate for a daily cross-sectional signal; the
  quintile spread (+0.41% per 5 days, monotone Q1→Q5) is directionally consistent.
- Confounding: the factor correlates strongly with short-term volatility
  (baseline rank corr vs. vol10 = -0.19 sign convention aside, illiquidity and
  volatility are mechanically linked via |return| in the numerator). Part of the
  predictive power may be a volatility/lottery or reversal effect rather than pure
  Amihud illiquidity. Correlation with ret5 (+0.03) and amount12 (+0.08) is small.
- Microstructure: |return|/amount is inflated on low-amount days; treating amount==0
  as NaN mitigates division artifacts but tiny amounts still produce large values.
- Sample: single market (CSI500 members), 2022–2023 only; no out-of-sample period.
- This is exploratory evidence only — no performance claims, no transaction costs,
  no capacity analysis.

## Why negative evidence can be valid here
Even if the result had opposed the assigned direction, that would still be informative:
a statistically significant negative RankIC (with the same 100-day / |mean| / p gates)
would falsify the +1 hypothesis as stated and document a robust reversal-style regularity
in this panel. Failing to confirm a prior is a legitimate experimental outcome — provided
the factor was specified before evaluation (it was), the direction was not flipped after
seeing results (it was not), and the test had adequate power (463 days, t = 4.1 here).
Silent direction-flipping or threshold-shopping would invalidate such evidence; a single
pre-registered directional test does not.
