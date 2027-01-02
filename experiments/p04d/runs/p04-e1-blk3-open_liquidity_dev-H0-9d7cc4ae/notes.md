# Research notes — liquidity instability factor (pre-registration)

## Hypothesis (written BEFORE first evaluation)
Day-to-day instability of trading liquidity — measured as the mean absolute log change of
daily traded amount over a trailing 5-day window — is a priced liquidity-risk signal.
Stocks whose trading activity swings sharply (bursty informed/speculative flow, unstable
market-making) are harder to exit and carry higher adverse-selection risk, so investors
demand compensation: they should earn LOWER subsequent returns.

## Expected sign
Assigned direction: **-1** (higher instability => lower 5-day forward return, open(t+6)/open(t+1)-1).
Predicted mean daily RankIC < 0.

## Falsifier (declared in advance)
The hypothesis is falsified if the mean daily RankIC is >= 0 with |mean| >= 0.01 and
two-sided p <= 0.05 (Newey-West t, lag 10). A small or statistically insignificant mean
(|mean| < 0.01 or p > 0.05) counts as "insufficient" evidence, not a flip. No post-hoc
sign changes will be made.

## Incrementality requirement
The signal must add value beyond (a) short-term reversal (negative past 5-day return) and
(b) short-term realized volatility (std of daily returns over past 5 days). Test: daily
cross-sectional residualization of the factor on both controls; residual must keep the
negative sign with comparable magnitude.

## Stability requirement
Split the sample by year (2022 vs 2023) and by sign of the market's mean daily return
(up/down regimes). The negative IC should not be driven by a single year or regime.

## Second evaluation (pre-registered before running it)
Same hypothesis and expected sign (-1), applied to the residual factor: daily
cross-sectional residual of the instability measure after regressing out 5-day
reversal and 5-day realized volatility. Falsifier for incrementality: residual
mean RankIC loses the negative sign or becomes insignificant (|mean| < 0.01 or
p > 0.05), which would mean the signal is just repackaged reversal/volatility.

## Extreme-signal check
Top decile of instability should have lower mean 5-day forward returns than the bottom
decile, consistent with the liquidity-risk narrative.
