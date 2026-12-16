# Report — LIQ-INST: Liquidity Instability Factor (CSI500 member panel, 2022–2023)

## Factor definition
For each stock and day (backward-looking only, no imputation):

- Daily Amihud illiquidity: `a(t) = |close-to-close return| / traded amount`
- **LIQ-INST(t) = std over trailing 20 days (min 10 obs) of log(a)**, masked to
  tradable, in-CSI500 observations. Output: dates × instruments, NaN at gaps.

## Pre-registered hypothesis and falsifier (see notes.md, written before run 1)
- **H1:** higher liquidity instability → **lower** 5-day forward returns
  (open t+1 → open t+6). Expected direction **-1**.
- **Falsifier:** mean RankIC ≥ 0, or |mean| < 0.01 with p > 0.05.
- **H2 (pre-registered before run 2):** the signal keeps its negative sign after daily
  cross-sectional orthogonalization against trailing 20d return volatility (basic
  volatility), past 5-day return (basic reversal), and 20d mean log Amihud
  (illiquidity level). Falsifier: residual mean IC ≥ 0 or |mean| < 0.01 / p > 0.05.

## Results

| Run | Signal | Days | Mean RankIC | NW t (lag 10) | p | Verdict |
|-----|--------|------|-------------|----------------|------|---------|
| 1 | Raw LIQ-INST | 468 | **-0.02855** | -2.35 | 0.019 | **supports H1** |
| 2 | Residual (vs vol20, ret5, illiq. level) | 468 | -0.00027 | -0.03 | 0.975 | **H2 falsified — no incremental value** |

**Stability across regimes/years (run 1, descriptive):**
- Annual mean IC: 2022 = -0.0218, 2023 = -0.0352 — sign-consistent in both years.
- Volatility regimes: high-vol days (n=229) IC = -0.0208; low-vol days (n=229) IC = -0.0339 —
  negative in both regimes, somewhat stronger in calm markets.

**Extreme signals vs the economic narrative (run 1):**
- Quintile mean 5-day returns decline almost monotonically from Q1 (-0.0013) to
  Q5 (-0.00206); Q5−Q1 spread = -0.00076. The effect is a tilt across the distribution,
  not a single-bucket artifact.
- Top-decile instability episodes are dominated by the **price-down / volume-down**
  quadrant (34% of cases): the most unstable liquidity occurs when price falls on
  evaporating volume — selling into thin, fragile order books. This matches the
  narrative of adverse selection and fragile liquidity provision rather than, say,
  chaotic but two-sided high-activity days.

## Interpretation
The raw instability signal is directionally correct and significant (supports the assigned
direction -1), stable across years and volatility regimes, and its extreme tail behaves as
the narrative predicts. However, it correlates with trailing volatility (rank corr +0.29
with vol10) and the pre-registered residual test shows **zero incremental predictive power**
after controlling for volatility, reversal, and illiquidity level. The honest conclusion:
LIQ-INST is a repackaged volatility/illiquidity-level effect; as a *standalone* instability
measure it supports the hypothesis, but it adds **no incremental value** over basic
volatility/reversal controls.

## Why the negative evidence is valid
- H2's falsifier was written in notes.md **before** the residual evaluation; the outcome
  (|mean| ≈ 0.0003, p = 0.975) triggers it exactly, and no sign was flipped post hoc.
- A null residual IC with 468 days and tight NW inference is informative: it bounds any
  true incremental effect to be very small, which is precisely the claim under test
  ("instability matters *beyond* volatility/reversal"). Absence of evidence here comes with
  adequate power (the raw signal with a comparable magnitude was easily detected in run 1),
  so the null is meaningful rather than merely underpowered.

## Limitations
- Exploratory only; no performance claims. Two years, one market segment (CSI500), one
  horizon (5 days); no multiple-testing correction across the design choices (window 20,
  log-Amihud parameterization) — a different window might fare differently.
- Rank-based IC ignores magnitudes and transaction costs; the Q5−Q1 spread (-0.076% over
  5 days) is far below realistic cost levels.
- The residual test controls only three baselines; other controls (e.g., size, turnover
  level, beta) were not included, so subsumption is demonstrated only for the pre-registered set.
- `amount` units are unverified, but the rank-IC methodology makes the factor scale-invariant.
