# Report: Traded-Value Ratio (amount / trailing 12-session mean of amount)

## Factor definition

`factor(t, i) = amount(t, i) / mean(amount(t-11..t, i))`

- Trailing 12-session arithmetic mean **including today**, computed with
  `rolling(12, min_periods=12)` so a **full 12-session window of valid
  observations is required**; fewer than 12 valid observations → NaN.
- No imputation, no filling; inactive/filtered observations stay NaN
  (NaN rate of the factor on the panel: 3.57%).
- Axes preserved exactly: 484 dates × 729 instruments (CSI500 member-only
  panel, 2022–2023).

## Hypothesis and assigned direction

Hypothesis: high traded value predicts **higher** future returns.
Assigned direction: **+1** (never flipped after seeing results).

## Evaluation results (single archived run, exp-001-3572e2e0)

| Statistic | Value |
|---|---|
| days (valid RankIC days) | 467 |
| mean daily RankIC | **−0.00661** |
| Newey-West t (lag 10) | −0.7984 |
| two-sided p | 0.42464 |
| annual mean IC | 2022: −0.0084, 2023: −0.0049 |

## Verdict: `insufficient`

Decision table applied mechanically:

- days ≥ 100 ✓ (467)
- |mean| = 0.00661 **< 0.01** ✗
- p = 0.4246 **> 0.05** ✗

Two of the three directional gates fail, so the verdict is `insufficient`.
Although the point estimate is negative (opposite to the assigned +1), it is
small and statistically indistinguishable from zero (|t10| = 0.80 < 1.96).
This is a **precise-ish null, not falsification**: `opposes` would require
statistically significant opposite-sign evidence (|mean| ≥ 0.01 AND p ≤ 0.05
AND sign(mean) ≠ direction), which is not met.

## Why negative evidence may be valid here

Failing to support the hypothesis is itself informative. The factor was
constructed with no peeking at returns (pure amount normalization), the
evaluation covers 467 decision days and ~232k valid cells, and the result is
consistent across both years (2022 −0.0084, 2023 −0.0049) and across
volatility regimes (high-vol −0.0092, low-vol −0.0052). A true economically
meaningful liquidity-momentum effect at +1 would be expected to show a
positive mean IC; instead the estimate hovers slightly below zero with a
confidence interval spanning zero (roughly ±0.016 at 95%). The null also
aligns with the baseline diagnostics: the factor correlates 1.00 with the
`amount12` baseline (it is a rescaled dollar-volume measure) and the
Q5−Q1 5-day return spread is ≈ 0 (1e-05), i.e. no monotone return
ordering by traded-value ratio. Negative (null) evidence here validly
indicates that, on this panel and horizon, relative traded value carries no
reliable directional return signal in either direction.

## Limitations

- **Exploratory only**: one specification, one horizon (5 days), one panel
  (CSI500 members, 2022–2023). No performance claims are made.
- The factor is highly correlated (1.00) with the `amount12` baseline, so
  this test largely re-tests dollar-volume level rather than an orthogonal
  surprise in traded value.
- Newey-West lag 10 with daily decisions; autocorrelation beyond 10 days or
  cross-sectional dependence structures could alter standard errors.
- Inactive observations are NaN by design; stocks with short amount history
  are excluded by the full-window rule, which slightly truncates the
  cross-section early in each membership spell.
- Multiple-testing: this is 1 of potentially many specifications a researcher
  might try; a single null does not rule out effects at other horizons,
  windows, or normalizations.
