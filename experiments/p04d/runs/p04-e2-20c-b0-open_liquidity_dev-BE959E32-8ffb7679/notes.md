# Pre-registration (written BEFORE any evaluation run)

## Hypothesis
Daily instability of trading liquidity — day-to-day dispersion of price impact
(Amihud-style |return| per yuan of traded value) over a trailing 10-day window —
is a state variable for fragile/erratic liquidity provision. Stocks whose
liquidity has been erratic recently carry elevated execution risk and are more
likely to host informed/impactful flow, so they should underperform over the
next five trading days, *even after controlling for* basic price volatility and
short-term reversal.

## Operationalization
- raw instability: rolling 10d std of log1p(|ret_t| / amount_t)
- controls (same window): 10d std of daily returns (volatility), 5d past return (reversal)
- final factor: cross-sectional OLS residual of instability on [1, volatility, reversal],
  computed day by day. The factor is therefore the *incremental* instability signal.

## Expected sign (assigned direction: -1)
Mean daily RankIC vs 5-day forward return open(t+6)/open(t+1)-1 should be
NEGATIVE (mean <= -0.01, two-sided p <= 0.05, >= 100 days).

## Falsifier
The hypothesis is falsified if the mean daily RankIC of the neutralized factor is
positive with |mean| >= 0.01 and p <= 0.05 (would support the opposite sign), or if
|mean| < 0.01 / p > 0.05 (no detectable incremental information beyond volatility
and reversal). No sign flips after seeing results; a null or negative-for-hypothesis
result will be reported as-is.

## Regime/robustness plan (after first aggregate result)
Split the returned daily IC series by calendar year (2022 vs 2023) and check sign
consistency; inspect whether extreme-signal days (most negative IC days) coincide
with the economic narrative (liquidity instability predicting drawdowns).
