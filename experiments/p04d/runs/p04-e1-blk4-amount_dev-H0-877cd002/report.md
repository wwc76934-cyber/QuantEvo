# Report: Traded-Value Spike as a Predictor of Future Returns

## Hypothesis
High traded value predicts HIGHER future returns. Factor = `amount_t / mean(amount_{t-11..t})`
(trailing 12-session arithmetic mean, inclusive of today). A full 12-observation window is
required; the factor is NaN otherwise. Assigned direction: **+1**.

## Result (single trial, exploratory)
| Metric | Value |
|---|---|
| Days (valid IC observations) | 467 |
| Mean daily RankIC | **-0.0066** |
| Newey-West t (lag 10) | -0.80 |
| Two-sided p | 0.425 |
| Annual mean IC | 2022: -0.0084, 2023: -0.0049 |
| Q5 - Q1 5d spread | ~0.0000 |

Decision thresholds (>=100 days, |mean| >= 0.01, p <= 0.05, sign matching +1) are **not met**.

## Verdict: `insufficient`
The estimated IC is negative — the *opposite* sign of the assigned hypothesis — but its
magnitude (0.0066) is far below the 0.01 evidence bar and statistically indistinguishable
from zero (t = -0.80, p = 0.42). Quintile spreads are essentially flat. The data neither
support nor reliably oppose the hypothesis that traded-value spikes precede higher returns.

## Why negative evidence may be valid here
- **Pre-registered direction**: direction was fixed at +1 before evaluation; no flipping after
  seeing results. A negative point estimate therefore counts *against* the hypothesis, and the
  failure is on both sign and significance.
- **Adequate sample**: 467 daily IC observations over two calendar years, both years negative
  (-0.0084 and -0.0049), so the null result is not an artifact of one regime.
- **Consistency check**: the factor is by construction nearly pure relative amount level
  (baseline rank correlation with amount12 = 1.0), and its residual correlation with short-term
  reversal (ret5 = 0.36) suggests any mild negative drift is consistent with reversal being
  priced in — i.e., high-turnover names slightly *underperform*, the opposite of the hypothesis.
- **Limitations**: single factor specification (no conditioning on price trend or volatility);
  2022–2023 CSI500 window only; RankIC with 5-day overlapping horizons handled via Newey-West
  but still sensitive to cross-sectional correlation structure; exploratory only — no
  performance claims are made.
