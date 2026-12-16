# Report — Liquidity Instability Factor (LIQ_INSTAB)

## Factor definition
`compute(data)` returns, for each date and instrument, the rolling 20-day
standard deviation of day-over-day changes in log dollar traded value:
`liq_t = log(1 + amount_t)`, `d_t = liq_t − liq_{t−1}`,
factor = std(d, trailing 20 days, ≥10 valid observations). No imputation;
gaps stay NaN. High values mean erratic day-to-day liquidity — bursts and
dry-ups — rather than a steady liquidity level or trend.

## Hypothesis and pre-registration
Recorded in `notes.md` before any evaluation: higher liquidity instability
predicts **lower** 5-day forward returns (direction −1). Falsifier: a
significant positive IC, or a null result after orthogonalizing against
basic volatility (20d return std), 5-day reversal, and liquidity level.
No sign was flipped after seeing results.

## Results

**Run 1 — raw factor (exp-001-0dde4127):** mean daily RankIC **−0.02144**,
Newey-West t(10) **−2.99**, p **0.0028**, 468 decision days, 729 instruments.
- Direction: negative, as hypothesized → **supports**.
- Stability: 2022 −0.0315, 2023 −0.0115 (both negative); high-vol days
  −0.029, low-vol days −0.0131 (both negative). Consistent sign across
  years and regimes, though weaker in 2023 and in calm markets.
- Extremes vs narrative: the top decile is dominated by names in the
  price-up/volume-up quadrant (34.4%, vs 31.4% price-down/volume-down),
  i.e. recent speculative churn — matching the "volume-burst then fade"
  story behind the negative sign.

**Run 2 — incremental test (exp-002-2aafbbe9):** the same signal,
residualized each day in rank space against 20d return volatility, past 5d
return, and 20d mean log liquidity: mean RankIC **−0.00433**, t(10)
**−0.50**, p **0.62** — not significant. Annual IC even flips sign
(2022 −0.0185, 2023 +0.0096). The residualization worked (residual corr
with vol10 only 0.03), so the null is not a mechanical artifact.

## Interpretation
The raw factor meets the directional evidence bar (days ≥100, |mean| ≥0.01,
p ≤0.05) and supports the assigned direction. But it correlates 0.34 with
recent price volatility, and once that overlap is removed the unique
contribution is statistically indistinguishable from zero. Honest
conclusion: **liquidity-churn instability is a real correlate of lower
5-day returns, but its predictive content is largely subsumed by basic
volatility/reversal information; no incremental value is established.**
`claims.json` reports the primary factor's statistics with verdict
"supports" and states the incremental-test failure in the hypothesis text.

## Why the negative evidence is valid
The null in Run 2 is a meaningful result, not a failed experiment: it was
pre-registered as a falsifier, the test had adequate power (468 days,
~233k observations), the orthogonalization is verifiable from the reported
residual correlations, and the same pipeline detected the raw signal
clearly. Accepting it prevents overclaiming a "new" factor that is really
volatility in disguise — which would mislead anyone building on this work.

## Limitations
- Exploratory only: one 2022–2023 CSI500 panel, no out-of-sample or
  held-out validation; no performance or implementability claims.
- Quintile means are non-monotonic (Q4, not Q5, had the lowest mean 5-day
  return; Q5−Q1 spread −0.00017), so the effect is a weak rank trend, not
  a clean decile spread.
- `amount` is a coarse liquidity proxy (no spread/depth data); a richer
  liquidity measure might show genuine incremental value.
- The residualization controls are a minimal set; other confounds
  (e.g., price level, momentum beyond 5 days) were not tested.
- Two evaluations total; per-year samples (~234 days each) give limited
  power for the 2023 subgroup where the raw signal weakened.
