# Pre-registered hypothesis (written BEFORE any evaluation)

## Factor: Liquidity Churn Instability (LCI), orthogonalized
Daily measure of instability in trading liquidity: over a 20-day window, the RMS of
day-over-day changes in log dollar volume (amount),

    LCI_t = sqrt( mean_{k in window} ( log(amount_t-k) - log(amount_t-k-1) )^2 )

requiring >= 12 valid daily changes. Raw LCI is then cross-sectionally orthogonalized
each day against two basic controls (z-scored, OLS with intercept, residual kept):
  - vol20: std of daily close-to-close returns over 20 days (basic volatility)
  - rev5:  past 5-day close-to-close return (basic reversal)
The residual is the traded factor: instability of liquidity NOT explained by price
volatility or recent reversal.

## Hypothesis
Stocks whose trading liquidity is unstable (large day-to-day swings in dollar volume)
attract speculative, inattentive flow and face uncertainty premium / unwind pressure;
after orthogonalization, high residual liquidity churn predicts LOWER subsequent
5-day returns (open t+6 / open t+1 - 1).

## Expected sign (assigned direction): -1
Mean daily RankIC < 0.

## Falsifier
The hypothesis is falsified if the mean daily RankIC of the orthogonalized LCI is
positive (>= 0), or if |mean| < 0.01 with p > 0.05 on < 100 days (insufficient), i.e.
no reliable negative relation. No sign flips after seeing results: a positive or
insignificant mean will be reported as opposes / insufficient respectively.

## Evaluation criteria (fixed in advance)
- >= 100 days, |mean RankIC| >= 0.01, two-sided normal p <= 0.05 for directional evidence.
- Stability: annual mean IC should be same sign in both 2022 and 2023.
- Extremes: top-decile LCI should have lower mean forward 5-day return than bottom decile.
