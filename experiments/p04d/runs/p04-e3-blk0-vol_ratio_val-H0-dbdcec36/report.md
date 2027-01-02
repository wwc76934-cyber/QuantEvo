# Volatility-Ratio Factor (5d std / 20d std) — Exploratory Validation

## Factor definition
`ratio(t) = std5 / std20`, where `std_w` is the population (ddof=0) standard deviation of the
last `w` daily log returns of `hfq_close`. Both rolling windows require full completeness
(`min_periods = w`); observations with incomplete windows, NaN inputs, infinite ratios, or a
degenerate zero 20d std are left NaN. No imputation. Output is a dates x instruments float
frame with the same axes as the input panel.

## Pre-registered test
- Horizon: 5 sessions, forward return `open(t+6)/open(t+1) - 1`, paired daily ranks (RankIC).
- Assigned direction: **-1** (higher ratio -> lower forward returns).
- Evidence gate: >= 100 valid days, |mean IC| >= 0.01, two-sided p <= 0.05, sign matching -1.

## Result (experiment exp-001-58f24179, 1 trial)
| Stat | Value | Gate |
|---|---|---|
| Valid days | 458 | pass (>=100) |
| Mean daily RankIC | **-0.01654** | pass magnitude; sign matches -1 |
| Newey-West t (lag 10) | -1.8771 | — |
| Two-sided p | **0.0605** | **fail** (> 0.05) |
| Annual mean IC | 2022: -0.0304, 2023: -0.0035 | — |

Supporting structure (exploratory, not gated):
- Quintile mean 5d returns are ordered in the assigned direction at the extremes:
  Q1 -0.036% vs Q5 -0.204% per 5d (Q5-Q1 spread -0.168%), though the middle quintiles are non-monotonic.
- Regime split: mean IC -0.0265 on high-vol days vs -0.0065 on low-vol days — the effect is
  concentrated in stressed markets.
- The ratio is not orthogonal to known styles: rank correlation with vol10 0.24, ret5 0.21,
  amount12 0.30, so any signal may partially repackage short-term reversal/volatility/liquidity effects.

## Verdict: insufficient
The point estimate is sign-consistent with the assigned direction (-1) and clears the
magnitude gate, but the two-sided p-value (0.0605) misses the pre-registered 0.05 threshold,
so the result does not qualify as directional evidence under the rule fixed before looking.

## Why the negative (insufficient) verdict may be valid
1. **The gate exists to suppress noise-chasing.** Under a true null, ~5% of such tests would
   still show p <= 0.05. A p of 0.06 with a small IC is exactly the borderline zone where
   accepting would inflate false-discovery risk; the conservative call is "not established".
2. **Temporal instability undermines the point estimate.** The mean IC is -0.0304 in 2022 but
   essentially zero (-0.0035) in 2023. The aggregate statistic is driven by one regime; a
   factor that worked only in 2022 has weak out-of-sample credibility, and this heterogeneity
   is precisely what inflates the Newey-West standard error and pushes p above 0.05.
3. **Correlation with crowded styles.** With rank correlations of 0.2-0.3 to vol10, ret5 and
   amount12, even a real effect may not be incremental; the null-ish 2023 could reflect the
   signal being arbitraged or regime-dependent rather than a stable anomaly.

## Limitations
- Single market (CSI500 members), 2022-2023 only (~458 trading days); no cross-market replication.
- Exploratory only: one pre-registered trial, but no adjustment for the wider research search
  that motivated the hypothesis; no performance or net-of-cost claims are made.
- Population std (ddof=0) is sensitive to single-day outliers; the ratio is unstable when the
  20d std is near zero (masked to NaN).
- Newey-West lag (10) and the gates were fixed a priori; other lag choices would shift p slightly
  around the threshold, which is itself a reason not to over-read the borderline result.
- Inactive observations are NaN in the source panel and were not imputed, so effective
  cross-sections shrink where coverage drops (post-65d tradable coverage 0.98).
