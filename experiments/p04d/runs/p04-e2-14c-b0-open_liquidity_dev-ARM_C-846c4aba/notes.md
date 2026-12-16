# Research notes — liquidity instability factor (LIQ_INSTAB)

## Hypothesis (recorded BEFORE any evaluation)
Stocks whose daily trading liquidity (amount) is unstable over the past week
(high short-run volatility of liquidity growth) are riskier / face more
informed-trading or attention shocks; investors demand a premium, so they
earn LOWER subsequent 5-day returns.

## Factor definition (pre-registered)
LIQ_INSTAB(t) = rolling std (5-day window, min_periods=3) of daily changes in
log(amount), i.e. the volatility of liquidity growth. Scale-free (log), daily,
cross-sectionally comparable. NaN where amount is missing/zero or window has
<3 observations. No imputation.

## Expected sign
Assigned direction: -1. Expected daily RankIC vs 5-day forward return
(open(t+6)/open(t+1)-1): NEGATIVE (higher instability -> lower returns).

## Falsifier (pre-registered)
If with days>=100 the mean daily RankIC is >= +0.01 with two-sided p<=0.05
(significant POSITIVE IC), the hypothesis is falsified. If |mean|<0.01 or
p>0.05, the result is a null -> verdict "insufficient" (valid negative
evidence). No post-hoc sign flips.

## Planned checks
- Incremental value vs basic volatility (5d std of daily returns) and
  reversal (past 5d return): rank-regression / orthogonalized IC.
- Stability across years (2022 vs 2023) and simple regimes (high/low
  cross-sectional market return days).
- Extreme decile: do the most unstable names underperform the most stable
  ones, consistent with the risk-premium narrative?
