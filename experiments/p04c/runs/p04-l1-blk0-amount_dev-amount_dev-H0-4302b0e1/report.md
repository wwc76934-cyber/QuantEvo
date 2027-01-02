# Report: Amount / Trailing 12-Session Mean Amount vs. Future 5-Day Returns

## Factor definition
`factor = amount_t / mean(amount_{t-11..t})`, a trailing 12-session arithmetic mean
**including today**, computed with `rolling(12, min_periods=12)` so a value is produced
only when all 12 observations in the window are valid; otherwise NaN. No imputation,
no file access inside `compute`. Output is a float DataFrame with the same dates x
instruments axes as the input panels.

## Hypothesis (assigned direction: +1)
High traded value relative to its own recent norm (a turnover-dollar spike) predicts
**higher** future 5-day returns, `open(t+6)/open(t+1) - 1`, daily RankIC with paired
ranks.

## Results (single pre-registered trial, no flipping)
| Statistic | Value |
|---|---|
| Days with valid IC | 467 |
| Mean daily RankIC | **-0.00661** |
| Newey-West t (lag 10) | **-0.80** |
| Two-sided p | **0.425** |
| Annual mean IC 2022 / 2023 | -0.0084 / -0.0049 |
| Q5 - Q1 quintile spread | ~0.0000 (1e-05) |

Evidence thresholds: >= 100 days (met, 467), |mean| >= 0.01 (not met, 0.0066),
two-sided p <= 0.05 (not met, 0.425).

## Verdict: insufficient
The point estimate is negative (-0.0066), i.e. opposite in sign to the assigned +1
direction, but it is small and statistically indistinguishable from zero
(t = -0.80, p = 0.43). It fails both the magnitude (|mean| >= 0.01) and significance
(p <= 0.05) requirements, so it constitutes **no directional evidence** for or against
the hypothesis. The verdict is `insufficient`, not `opposes`, because opposing the
assigned direction would itself require significant evidence in the negative direction,
which we do not have.

## Why negative evidence may be valid here (and its limits)
- A null or weakly negative result is a legitimate finding: if turnover-value spikes
  carried positive predictive power at the 5-day horizon in this universe, we would
  expect a clearly positive mean RankIC; instead the estimate straddles zero with a
  standard error large enough to cover both signs.
- The factor is mechanically almost identical to raw amount (baseline rank correlation
  of the level factor with `amount12` is 1.0), so this test effectively says the
  *recent-normalized* amount adds nothing beyond what amount already does (or does not
  do) at this horizon; the normalization does not rescue the hypothesis.
- Quintile spreads are flat (Q5-Q1 ≈ 0) and both volatility regimes show small negative
  means, so the null is not driven by one regime or tail of the distribution.
- Limitations: exploratory only, one market (CSI500 members), one 2022-2023 window,
  one horizon (5 days); 467 daily observations give limited power against small true
  effects; Newey-West lag 10 is an assumption; no transaction costs, and results must
  not be read as a performance claim.
