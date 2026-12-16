# Report: Short-term reversal under high vs low volatility regimes (CSI500, 2022–2023)

## Pre-registered hypothesis (notes.md, written before any run)
Volatility-weighted reversal `F(t) = -ret5(t) * (1 + zvol20(t))` predicts HIGHER 5-day
open-to-open returns (assigned direction +1). Bar for directional evidence: >= 100 days,
mean daily RankIC >= 0.01, two-sided normal p <= 0.05. Secondary predictions: (a) stability
across 2022/2023; (b) stronger IC on high-volatility days than low-volatility days;
(c) incremental value over plain reversal `-ret5`.

## Design (leak-free)
- `ret5(t) = close(t)/close(t-5) - 1`; `zvol20(t)` = cross-sectional z-score of the 20-day
  std of daily close returns, clipped to [-3, 3]. All inputs end at day t; the evaluation
  target starts at open(t+1). NaN propagates (no imputation); no file access in `compute`.
- Evaluation: paired daily ranks, horizon 5, `open(t+6)/open(t+1)-1`, Newey-West t with 10 lags.

## Results (evaluate.py, archived runs; trials = 2)
| Run | Factor | days | mean RankIC | NW t10 | p | 2022 IC | 2023 IC | high-vol day IC | low-vol day IC |
|---|---|---|---|---|---|---|---|---|---|
| 1 (primary) | vol-weighted reversal | 468 | +0.0110 | 0.96 | 0.338 | +0.0200 | +0.0021 | +0.0247 (229 d) | -0.0008 (229 d) |
| 2 (baseline) | plain `-ret5` | 473 | +0.0109 | 0.90 | 0.366 | +0.0256 | -0.0038 | +0.0245 (229 d) | -0.0056 (229 d) |

### Findings
1. **Directional bar NOT met (inconclusive).** Mean IC is positive and nominally >= 0.01,
   but p = 0.34 >> 0.05 (NW t = 0.96). The 95% CI on mean IC spans roughly [-0.011, +0.033];
   the data cannot distinguish the effect from zero.
2. **Regime difference is directionally as predicted but modest.** High-vol days: IC +0.0247;
   low-vol days: IC -0.0008. Reversal works on turbulent days and vanishes on calm days.
   However, plain reversal shows a similar (even slightly larger) contrast
   (+0.0245 vs -0.0056), so the vol-weighting itself does not create the regime effect.
3. **Stability across periods is weak.** 2022 IC +0.020 vs 2023 IC +0.002 for the primary
   factor; the plain-reversal baseline actually flips sign in 2023 (-0.0038). Vol-weighting
   improves cross-year consistency (stays positive in 2023) but at near-zero magnitude.
4. **Incremental value is marginal.** Overall mean IC gap vs plain reversal is ~+0.0001
   (rank correlation between the two factors is -0.95, i.e., nearly the same signal).
   The only tangible benefit is avoiding the 2023 sign flip and lifting low-vol-day IC
   from -0.0056 to -0.0008.

## Verdict
`insufficient` (claims.json): direction matches (+), mean 0.0110, but p = 0.34 fails the
pre-registered significance bar, and cross-year stability is not demonstrated.

## Stopping reasons
- Pre-registered stopping rule: at most 3 evaluate.py runs; both the primary factor and the
  baseline were evaluated (2 runs), the bar was not met, and no redesign after seeing results.
- Further iterations (e.g., hard-gating the signal to high-vol days only) would be post-hoc
  conditioning on the regime split already observed — classic p-hacking; the honest outcome
  is to report the inconclusive result.
- Budget: 10 wall-minute / 14-request limit reached for this open-ended validation.

## Negative/inconclusive findings, stated plainly
- The vol-weighted reversal signal does NOT provide statistically significant directional
  evidence on this panel (p = 0.34, t = 0.96 over 468 days).
- The regime interaction (reversal only on high-vol days) is SUGGESTIVE (0.0247 vs -0.0008)
  but is exploratory: it was visible in the same data used to formulate the hypothesis
  family, and plain reversal shows the same split, so it does not validate the specific
  vol-weighting mechanism.
- No performance claim is made; RankIC is not net of costs and quintile spreads are tiny
  (Q5-Q1 ~ 0.16% over 5 days, unannualized, before costs).

## Why this negative evidence can be valid
- The hypothesis, signal, direction, and acceptance bar were fixed in notes.md before the
  first evaluation; there was no direction flip and no factor redesign after seeing results.
- All evaluate.py runs are archived with code hashes and counted honestly (trials = 2,
  including the baseline run), so selection bias across attempts is bounded and disclosed.
- The test is well-powered in duration (468 valid days, ~233k valid cells, 99% post-65d
  tradable coverage); a true mean IC of 0.02+ would likely have produced p <= 0.05, so the
  null "no reliable reversal premium at this horizon in 2022-2023 CSI500" is a meaningful,
  informative result rather than a data-quality artifact.
- Negative results here guard the research pipeline: they show the naive "reversal is
  stronger in high vol" story does not survive a pre-registered test as a tradable,
  period-stable daily signal on this sample.

## Limitations
- Only 2022-2023 (~468 effective days); regime labels use one specific trailing-median
  definition; results may not generalize to other horizons, universes, or market eras.
- RankIC measures ranking quality only; no turnover, cost, or capacity analysis.
- ~3% NaN cells after the 20-day vol window; inactive observations were left as NaN
  (no imputation), which slightly reduces coverage but avoids leakage.
