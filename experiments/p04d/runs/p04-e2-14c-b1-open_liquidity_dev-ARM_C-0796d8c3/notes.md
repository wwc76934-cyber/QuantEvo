# Pre-registered hypothesis (written BEFORE any evaluation)

## Factor: Liquidity Jump Instability (LJI)
Day-to-day instability of trading liquidity, measured as the root-mean-square of
first differences of log(amount) over the past 5 days:

    d_t = log(amount_t) - log(amount_{t-1})
    LJI_t = sqrt( mean(d_t^2, t-4..t) )   requiring >= 4 valid diffs, else NaN

No imputation; NaN where amount is missing/inactive.

## Hypothesis
Stocks with erratic day-to-day trading value (liquidity jumps) carry elevated
transient-liquidity / dealer-inventory risk and often reflect attention- or
informed-flow shocks. Market participants demand compensation ex ante, so these
stocks underperform over the next week.

## Expected sign (assigned direction: -1)
Higher LJI  ->  LOWER 5-day forward returns  =>  daily RankIC(LJI, fwd ret) < 0.

## Falsifier
If the daily RankIC is statistically significantly POSITIVE (mean > 0, p <= 0.05,
days >= 100), the hypothesis is falsified. If |mean| < 0.01 or p > 0.05, the
result is insufficient (no directional evidence either way). No post-hoc sign
flips; a precise null is a valid negative result.

## Incremental-value plan (pre-registered)
Orthogonalize LJI against two basic controls, cross-sectionally each day:
  C1 reversal/momentum: past 5-day return (close_t/close_{t-5}-1)
  C2 volatility: std of daily log returns over past 5 days
If rank-IC of the LJI residual keeps the negative sign with comparable magnitude,
LJI carries information beyond basic volatility/reversal.

## Stability plan (pre-registered)
Split mean IC by calendar year (2022 vs 2023) and by simple volatility regime
(high/low cross-sectional vol days). Extreme-signal check: top-vs-bottom LJI
decile forward-return spread should be negative and roughly monotone.
