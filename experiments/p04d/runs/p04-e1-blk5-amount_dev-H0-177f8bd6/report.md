# Report: Traded-Value Ratio (amount / trailing 12-session mean of amount)

## Factor definition
- `factor = amount_t / mean(amount_{t-11..t})` (arithmetic mean, window includes today).
- `rolling(window=12, min_periods=12)`: a value is produced only when all 12 sessions in the window have valid (non-NaN) amount; otherwise NaN. No imputation.
- Output is a float DataFrame with exactly the same axes as the input wide frames; NaN for gaps/inactive observations.

## Hypothesis and assigned direction
- Hypothesis: high traded value predicts HIGHER future returns → assigned direction **+1**.
- Test: daily RankIC of the factor vs. 5-day forward return `open(t+6)/open(t+1) - 1`, paired daily ranks, Newey-West t with 10 lags.

## Results (run exp-001-6a351e20, CSI500 member-only panel, 2022–2023)
| Statistic | Value |
|---|---|
| Days (valid IC observations) | 467 |
| Mean daily RankIC | **-0.00661** |
| Newey-West t (10 lags) | -0.7984 |
| Two-sided p | 0.4246 |
| Annual mean IC | 2022: -0.0084, 2023: -0.0049 |
| Q5 − Q1 5-day spread | ≈ 0 (1e-05) |

## Verdict: **insufficient**
Decision criteria (≥100 days, |mean| ≥ 0.01, two-sided p ≤ 0.05, sign consistent with assigned direction):
- Days = 467 ✓
- |mean| = 0.00661 < 0.01 ✗
- p = 0.425 > 0.05 ✗
- Sign is negative, opposite to the assigned +1 direction ✗

The evidence does not support the hypothesis. The point estimate is mildly negative (high traded-value ratio weakly associated with *lower* future returns), but it is statistically indistinguishable from zero. Per protocol, the direction was not flipped after seeing results.

## Why negative evidence may be valid here
- The test was pre-registered as directional (+1) before evaluation; a null or opposite-signed result is informative about the hypothesis as stated, not a failed implementation.
- The panel is member-only CSI500 with inactive observations NaN and no imputation, so the IC series reflects genuine tradable cross-sections (post-65d tradable coverage 0.988, NaN rate 0.036).
- 467 daily observations with a Newey-West correction is a reasonable sample for detecting effects of the hypothesized magnitude (|IC| ≈ 0.01); the confidence interval (roughly -0.023 to +0.010) excludes the kind of reliably positive IC the hypothesis requires.
- Quintile spreads are essentially flat (Q5−Q1 ≈ 0), corroborating the null at the portfolio level, not just the rank correlation.

## Limitations
- Exploratory evidence only: one specification (5-day horizon, rank IC, one normalization window of 12 sessions). No performance claims are made.
- 2022–2023 CSI500 covers a specific volatility regime; high-vol days showed slightly more negative IC (-0.0092) than low-vol days (-0.0052), but both are insignificant.
- The factor's level is dominated by the cross-sectional rank of raw amount (baseline rank correlation with trailing mean amount ≈ 1.0), so this test largely reflects "dollar volume level," not a pure relative-surge signal; other normalizations (e.g., log change, volume-based) were not tested.
- Single trial was run; no specification search, so no multiple-testing inflation — but also no robustness checks across horizons.
