# Report: Turnover-Spike Factor (amount / trailing 12-session mean of amount)

## Factor definition
- `factor = amount_t / mean(amount_{t-11..t})`, where the trailing mean includes today and is computed over a full 12-session window.
- Implementation: `amount.rolling(window=12, min_periods=12).mean()`, so the denominator (and hence the factor) is NaN whenever fewer than 12 valid observations exist in the window. No imputation; inactive observations remain NaN.
- Output is a float DataFrame with exactly the same axes (dates x instruments) as the input wide frames.

## Hypothesis (assigned direction: +1)
Higher traded value relative to its trailing 12-session mean (a turnover spike) predicts HIGHER 5-day forward returns (open(t+6)/open(t+1) - 1) in the CSI500 member-only panel (2022–2023).

## Results (evaluation harness, horizon=5, paired daily ranks)
- Days with valid IC: 467
- Mean daily RankIC: -0.00661
- Newey-West t (lag 10): -0.798
- Two-sided normal p: 0.425
- Annual mean IC: 2022 = -0.00838, 2023 = -0.00488

## Verdict: insufficient
Evidence requirements were 100+ days, |mean IC| >= 0.01, and two-sided p <= 0.05. The result fails all directional thresholds: |mean| = 0.0066 < 0.01 and p = 0.42 >> 0.05. The sign is also opposite to the assigned +1 direction (negative mean IC), but because the estimate is statistically indistinguishable from zero, this is **not** evidence for the opposite (-1) direction either. The correct conclusion is insufficient evidence, not a reversal.

## Why negative evidence may be valid here
- The point estimate is negative in both years (2022 and 2023 annual ICs are both below zero), so the failure is not driven by a single regime; the direction is consistently, if weakly, opposite to the hypothesis.
- A turnover spike relative to its own trailing mean is classically associated with short-term overextension/reversal in A-share panels; a negative (or null) sign is economically plausible rather than a data artifact.
- With 467 daily observations and NW t = -0.80, the data cannot reject "no effect" in the assigned direction. Claiming support would be unjustified; claiming the opposite direction would require the same thresholds to be met with the sign flipped, which they are not.

## Limitations
- Exploratory evidence only: one specification, one horizon (5 days), one panel (CSI500 members, 2022–2023). No performance claims are made.
- Trials = 1: no specification search was performed; the factor was defined before evaluation and the direction was fixed in advance (+1) and not flipped after seeing results.
- The panel is already filtered to CSI500 members with inactive observations NaN; survivorship/membership effects may still influence cross-sectional ranks.
- Newey-West with 10 lags is a parametric correction; if daily ICs have heavier dependence than assumed, the effective p-value could differ.
- Amount is not deflated by float shares, so the factor mixes price-level and liquidity effects; a share-adjusted turnover definition might behave differently.
