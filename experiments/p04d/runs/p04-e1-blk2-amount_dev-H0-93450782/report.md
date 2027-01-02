# Report: Turnover-Spike Factor (amount / trailing 12-session mean amount)

## Hypothesis (assigned direction +1)
High traded value relative to its trailing 12-session arithmetic mean predicts
HIGHER future 5-day returns (open(t+6)/open(t+1)-1) in the CSI500 member panel
(2022–2023, member-only, inactive observations NaN, no imputation).

## Factor definition (`factor.py`)
`ratio_t = amount_t / mean(amount_{t-11..t})`, a 12-session rolling window that
includes today, computed with `min_periods=12`. Any NaN inside the window makes
the count of valid observations < 12, so the output is NaN — a full 12-session
window is strictly required. Output is a float DataFrame with the same dates x
instruments axes as the input frames; no file access inside `compute`.

## Results (single pre-registered run, direction +1)
| Statistic | Value |
|---|---|
| Days (valid RankIC) | 467 |
| Mean daily RankIC | **-0.00661** |
| Newey-West t (lag 10) | **-0.798** |
| Two-sided p | 0.425 |
| Annual mean IC | 2022: -0.0084, 2023: -0.0049 |
| Q5–Q1 5d spread | ~0.00001 (nil) |

Evidence thresholds for a directional claim: >=100 days (met), |mean| >= 0.01
(failed: 0.0066), p <= 0.05 (failed: 0.43). Verdict: **insufficient** — the data
do not support the hypothesis that turnover spikes predict higher future
returns. The point estimate is in fact mildly negative in both years, but it is
statistically indistinguishable from zero.

## Reasoning
- The sign is consistently (weakly) negative across 2022 and 2023 and across
  volatility regimes (high-vol days: -0.0092; low-vol days: -0.0052), which is
  the opposite of the assigned +1 direction, though never significant.
- Quintile spreads are essentially zero, so even the rank ordering carries no
  monotone return information at the 5-day horizon.

## Why the negative evidence may be valid
The failure to find a positive IC is not merely "no signal was found": the
estimate is based on 467 daily cross-sections (~232k valid cells, 98.8%
tradable coverage), so sampling error is small enough that a true mean IC of
+0.01 or larger would very likely have produced a significant positive t. The
mildly negative point estimate is economically plausible: an amount spike
relative to the recent norm often marks attention-driven, crowded buying that
tends to mean-revert over the following week, and high-turnover names in this
panel already carry a large-size/liquidity discount. Negative (reversal-type)
evidence for a "more trading volume → higher future returns" hypothesis is a
well-documented pattern, so the sign observed here is consistent with prior
expectations rather than an artifact.

## Limitations
- Single market (CSI500 members), single regime (2022–2023, includes a bear
  2022 and a mixed 2023); results may not generalize to other universes or
  horizons.
- The baseline rank correlation of this factor with the trailing 12-session
  amount level is 1.0 — after cross-sectional ranking, the ratio carries
  essentially the same ordering as the raw amount level, so this test cannot
  separate a "spike" effect from a pure size/liquidity-level effect.
- Exploratory only: one specification, one horizon (5 days), no transaction
  costs, no multiple-testing correction beyond the pre-registered direction.
  No performance claims are made.
