# Report — LIQ-INST: daily instability of trading liquidity

## Hypothesis (pre-registered in notes.md before any evaluation)
**H1:** Stocks whose trading liquidity is unstable day-to-day earn **lower**
subsequent 5-day returns. Assigned direction: **-1**.

**Operationalization:** composite, rank-averaged within each cross-section of
- **A)** coefficient of variation of daily traded value over trailing 20 days,
- **B)** rolling 20-day standard deviation of daily log-changes in the Amihud
  price-of-liquidity (|ret| / amount).

**Economic narrative:** liquidity instability raises execution/exit risk
(Acharya–Pedersen-style premium) and erratic turnover marks fragile, churn-driven
positioning that should unwind — hence *lower* forward returns.

**Pre-registered falsifier:** mean RankIC ≥ 0 with p ≤ 0.05 → *opposes*; |mean| < 0.01
or p > 0.05 or < 100 days → *insufficient*. No post-hoc sign flips.

## Result (submitted factor = composite; exp-001-a2d28bc6)
- 465 valid days, mean daily RankIC = **+0.01786**, Newey-West t(10) = **2.04**,
  two-sided p = **0.041** → significant in the **opposite** direction.
- **Verdict: opposes** the assigned direction -1. Recorded as such in claims.json.

## Pre-registered follow-ups (each registered in notes.md before its run)
1. **Robustness of the opposition (exp-002):** simplest single component
   (CV of amount) alone: mean IC = **-0.02502**, t = -2.88, p = 0.004 — significant
   in the *assigned* direction. The opposition is therefore **not robust across
   operationalizations**; the composite's positive sign must come from component B.
2. **Decomposition (exp-003):** Amihud-instability component B alone: mean IC =
   **+0.0489**, t = 4.33, p ≈ 2e-5 — confirms B (positive, strong) swamped A
   (negative, weaker) inside the composite.

## Incremental value relative to basic volatility/reversal
- Composite vs basics: rank correlation with 10d volatility **0.07**, with 5d past
  return **0.08**, with 12d amount **-0.02** → nearly orthogonal; its (opposing)
  signal is *incremental*, not a repackaged vol/reversal factor.
- CV-only correlates **0.31** with vol10 → roughly a third of its information
  overlaps volatility; its supporting IC (-0.025) is partly, but not fully, a
  volatility/reversal effect.
- Amihud-only correlates **-0.22** with vol10 → distinct from, and opposite in sign
  to, the volatility factor; its +0.049 IC cannot be explained by basic vol/reversal.

## Stability across years and regimes
- Composite: 2022 +0.005 vs 2023 +0.030; high-vol days +0.006 vs low-vol +0.029 →
  **unstable** in sign-magnitude across both cuts.
- CV-only: 2022 -0.045 vs 2023 -0.006; high-vol -0.037 vs low-vol -0.011 →
  direction-consistent but magnitude concentrated in 2022 / high-vol regimes.
- Amihud-only: 2022 +0.051 vs 2023 +0.047; high-vol +0.044 vs low-vol +0.052 →
  the **only** component stable across years and regimes.

## Extreme signals vs the economic narrative
Top decile of the composite is dominated by **price_up / volume_up** stocks (33%,
vs 15% price_down/vol_up) — i.e., stocks in active, rising, high-turnover moves.
That is a **momentum/attention-continuation** profile, *not* the fragile-churn
profile my narrative predicted. For the Amihud component the top decile is
dominated by price_down/vol_down (30%) — falling, quiet names — again contrary to
the "erratic liquidity = fragile speculation" story. The extreme-signal evidence
therefore **contradicts** the pre-registered narrative rather than supporting it.

## Interpretation
"Instability of liquidity" is not monolithic in this panel:
- Instability of the **price** of liquidity (Amihud swings) is a strong, stable
  **positive** predictor of 5-day returns (exploratory; opposite to assigned).
- Instability of traded **value** (CV of amount) is a weaker, less stable
  **negative** predictor, partially overlapping volatility.
My composite mixed them and netted out positive. The honest primary claim is the
composite's **opposes** verdict; the component split is exploratory and must not be
used to retro-fit a "supports" claim.

## Limitations
- Exploratory evidence only; no performance claims. Single market (CSI500),
  single window (2022–2023), 5-day horizon.
- The composite's p = 0.041 is marginal; with 3 trials, multiplicity inflates
  false-positive risk for the component findings.
- CV-only's support for the assigned direction overlaps volatility (r = 0.31), so
  it may partly restate known vol/reversal structure.
- Amount units and suspension handling follow the panel's NaN convention; no
  imputation was applied, so long-suspended names drop out of rankings.

## Why the negative evidence is valid
The composite was designed, its sign and falsifier fixed in notes.md **before** the
first evaluation, and the evaluation returned a statistically significant result in
the wrong direction (p = 0.041). Reporting it as "opposes" — rather than flipping
the factor sign, swapping in the favorable component, or re-tuning the window —
is exactly what makes the result informative: it falsifies the pre-registered
hypothesis as operationalized and shows that a plausible, well-motivated liquidity
instability measure does not carry the hypothesized premium in this panel. A
negative result arrived at this way is falsifiable, reproducible (code hash and
result fingerprint archived per run), and constrains future hypotheses: any
"liquidity instability" premium claim in CSI500 must first explain why the
Amihud-swing component predicts *higher* returns so consistently.
