# Pre-registered research notes (written BEFORE any evaluation)

## Hypothesis
Daily instability in trading liquidity — erratic day-to-day swings in dollar
trading value — is a negative predictor of five-day forward returns
(open t+6 / open t+1 - 1), measured by daily cross-sectional RankIC.

## Measure (factor)
LIQ_INSTAB = rolling std over the trailing 5 days of daily log-changes in
dollar amount (std of diff(log(amount)), window 5, min 4 valid changes),
masked to CSI500 members on tradable days. Scale-free; captures how
"jumpy" a stock's traded value is, independent of its liquidity level.

## Incremental version (main test)
Cross-sectionally residualize LIQ_INSTAB each day against two basic
benchmarks: (a) reversal = past 5-day close-to-close return, and
(b) volatility = std of daily returns over trailing 20 days.
The traded signal is the regression residual, so any RankIC is
incremental to volatility and reversal by construction.

## Expected sign
Direction assigned: -1. Higher liquidity instability -> LOWER 5-day returns.

## Economic narrative
Sudden, erratic surges in traded value in A-shares typically reflect
attention/lottery-driven speculative churn or informed trading around
events. Liquidity that appears and disappears raises execution risk and
tends to coincide with transient price pressure that mean-reverts, so
high-instability names should underperform over the next week.

## Falsifier (pre-specified)
The hypothesis is FALSIFIED if the mean daily RankIC of the incremental
factor is >= 0 (wrong sign), or if |mean| < 0.01 / p > 0.05 / < 100 days
(no detectable effect). No post-hoc sign flips will be made; a valid
negative result (significant OPPOSITE sign, or well-powered zero) will be
reported as opposes / insufficient respectively.

## Stability requirement
Effect should not flip sign across 2022 and 2023 (checked via annual mean
IC reported by the evaluation CLI).
