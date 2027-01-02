# Report: Liquidity Instability Factor (LIF-20)

## Factor definition
LIF-20(t,i) = std over trailing 20 days (min 12 valid obs) of log1p(daily traded amount).
Scale-free (log-levels), no imputation, NaN preserved for inactive observations.
Economic narrative: erratic liquidity reflects episodic attention, speculative in-and-out flow
and unstable market-making; prices set under such conditions are fragile, and liquidity
withdrawal tends to coincide with selling pressure — so high instability should precede LOW
5-day returns.

## Pre-registration
Hypothesis, expected sign (-1) and falsifiers were written to notes.md before any evaluation.
Two pre-registered runs: (1) raw LIF-20; (2) LIF-20 residualized vs 10d volatility + 5d
reversal (daily cross-sectional rank regression). Falsifier rule fixed in advance: if the
residual |t| < 1.6, the incremental claim fails and the verdict is "insufficient" — no
post-hoc sign flips or reinterpretation.

## Results (trusted evaluation CLI, 484 dates x 729 instruments, 467 scoring days)

### Run 1 — raw LIF-20 (exp-001-96a27a5d)
- Mean daily RankIC (5d): **-0.02902**, Newey-West t(10) = **-3.0855**, p = 0.00203
- Meets all directional thresholds: 467 days >= 100, |mean| 0.029 >= 0.01, p <= 0.05,
  sign matches assigned direction -1.
- Yearly stability: 2022 -0.0467, 2023 -0.0117 (both negative).
- Volatility regimes: high-vol days -0.0399, low-vol days -0.0154 (both negative; stronger
  when the market is stressed — consistent with the liquidity-fragility narrative).
- Quintile mean 5d returns: Q1 -0.00087 ... Q4 -0.00186, Q5 -0.00129; Q5-Q1 = -0.00042.
  Mostly monotone except a partial rebound in Q5.
- Extreme signals: top instability decile is dominated by the "price down & volume down"
  quadrant (36.2% of cells) — i.e., extreme instability episodes coincide with falling
  prices AND drying-up volume, which matches the liquidity-withdrawal story.

### Run 2 — incremental test (exp-002-88178d2a)
- Raw factor correlates with baselines: rank corr 0.357 with 10d volatility, 0.081 with 5d
  reversal, -0.111 with 12d amount level.
- After residualizing against volatility + reversal: mean RankIC **-0.00565**,
  t(10) = **-0.6285**, p = 0.53 — indistinguishable from zero.
- Residual yearly ICs flip sign: 2022 -0.0296, 2023 +0.0177; regimes: high-vol -0.0278,
  low-vol +0.0180.

## Verdict: insufficient (per pre-registered falsifier)
The raw factor shows a statistically significant negative RankIC in the assigned direction,
but the pre-registered incremental falsifier fired: after controlling for basic volatility
and reversal, the signal collapses (|t| = 0.63 < 1.6) and its sign is unstable across years
and regimes. LIF-20 is therefore largely a repackaged volatility signal, not an independent
liquidity-instability effect. Per the rule fixed before evaluation, the verdict is
"insufficient" rather than "supports" — the directional association exists, but the claim of
incremental value beyond volatility/reversal is not established.

## Why negative evidence may be valid here
- The evaluation is pre-registered with fixed thresholds and a fixed falsifier; a null
  residual IC is informative because the design had adequate power (467 days, ~232k valid
  cells) to detect effects of the size seen in the raw test (|IC| ~ 0.03 gives |t| ~ 3).
- The null is specific: it rules out *incremental* predictive content, not the raw
  correlation. Reporting it prevents the common failure mode of publishing a volatility
  proxy under a new name.
- Sign stability was checked in advance; the observed year/regime sign flips in the residual
  are exactly the fragility pattern the falsifier was designed to catch.

## Limitations
- Exploratory evidence only; no performance claims. Single market (CSI500 members, 2022-2023);
  results may not generalize to other markets or periods.
- RankIC with paired daily ranks; Newey-West lag 10 may not fully capture cross-day
  dependence of overlapping 5-day horizons.
- The residualization uses rank-space OLS; other control sets (e.g., adding amount level,
  which correlates -0.11 with the factor) might change the residual IC modestly.
- The Q5 rebound in quintile returns suggests a possible nonlinearity at the extreme that a
  linear IC does not capture; untested here.
- trials = 2: both runs were pre-registered; no additional variants were tried after seeing
  results.

## Reproduction
- factor.py: primary LIF-20 (run 1). The run-2 residual variant is documented above and was
  archived by the evaluation CLI with its own code hash (exp-002-88178d2a).
- incremental.py: local residual analysis script (its direct output was withheld by the
  harness; the same computation was re-run through the trusted CLI as run 2).
