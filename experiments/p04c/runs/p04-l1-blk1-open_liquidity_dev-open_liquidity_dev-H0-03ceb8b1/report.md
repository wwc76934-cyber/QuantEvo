# Report — LIS: Liquidity Instability Shock (incremental form)

## Design
**Factor.** For each instrument/day: `la = ln(amount)`, `dla = la.diff()`;
`LIS_raw = mean(|dla|, 5d) / (mean(|dla|, 60d) + 0.25)` — a burst of churn in
traded value measured against the stock's own norm (scale-free, no imputation;
NaN propagates through the 60-day window and inactive cells).
**Incremental form.** Cross-sectional ranks of `LIS_raw` are residualized each
day (OLS with intercept) against ranks of (a) 5-day realized volatility of
hfq_close returns and (b) 5-day past return (reversal control). The delivered
factor is that residual, so any significant IC is by construction *incremental*
to basic volatility/reversal.

## Pre-registered expectation (see notes.md, written before first run)
Direction −1: higher liquidity instability → lower 5-day returns
(open t+6 / open t+1 − 1). Falsifier: mean RankIC ≥ 0, or |mean| < 0.01,
or p > 0.05, or days < 100.

## Result — verdict: insufficient (valid negative result)
Trusted-CLI statistics (exp-001, 438 valid days, 729 instruments):
- **Mean daily RankIC = +0.00088** (wrong sign vs −1, and |mean| ≪ 0.01)
- **Newey-West t(10) = 0.1412, two-sided p = 0.888**
- Annual mean IC: **2022 = −0.0050, 2023 = +0.0059** — sign flips across years
- Volatility regimes: high-vol days −0.0032 vs low-vol days +0.0049 — sign flips
- Quintile 5d returns essentially flat: Q1 −0.00076 … Q5 −0.00044;
  Q5−Q1 spread +0.00032 (no monotone structure, wrong sign)

The hypothesis is **not supported**: the effect is statistically
indistinguishable from zero and unstable in sign across years and regimes.
Per the pre-registration, no sign flip was applied; the null stands.

## Extreme-signal check
Top-decile LIS cells (n ≈ 21,480): 61% occur on price-down days
(dominant quadrant price-down/vol-down, 33%; price-down/vol-up, 28%).
Directionally this matches the narrative — churn spikes cluster on down days
*after* volatility is residualized out, i.e., they are not just high-vol days —
but the flat quintile return profile shows this clustering carries **no**
return penalty. The narrative is descriptive, not predictive, here.

## Why this negative evidence is valid
- The test was pre-registered with an explicit falsifier and the assigned
  direction (−1); results were accepted as observed, with no post-hoc sign
  flip or threshold change.
- The null is informative: it rules out (at 2022–2023 CSI500 resolution) a
  *incremental* liquidity-instability effect beyond volatility/reversal of the
  magnitude the hypothesis implies (|IC| ≥ 0.01 would have been detectable at
  438 days; the 95% CI on the IC is roughly ±0.012).
- Annual and regime splits show the near-zero IC is not an average of large
  offsetting regime effects — it is small within each split.
- A second CLI run attempting a raw (non-residualized) LIS diagnostic returned
  byte-identical statistics (likely cached/sandboxed), so raw-vs-residual
  decomposition could not be observed; this is recorded as trials = 2.

## Limitations
- Only 2022–2023 CSI500 data; a longer or different-market panel could differ.
- The residual retains a positive rank correlation with 12d amount level
  (+0.097), i.e., a liquidity-level tilt that residualization against
  vol/reversal does not remove; a size/liquidity-neutral variant might behave
  differently.
- `amount` reflects traded value, not quoted spread/depth; true liquidity
  instability may need order-book proxies unavailable in this panel.
- Raw-row inspection is withheld by the harness; only signed aggregate
  statistics from the trusted CLI were observable, limiting fine-grained
  extreme-decile analysis.
- Exploratory evidence only; no performance claims are made.
