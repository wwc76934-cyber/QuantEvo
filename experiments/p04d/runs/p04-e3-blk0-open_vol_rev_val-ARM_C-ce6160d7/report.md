# Report: Short-term reversal under high vs low volatility regimes

## Pre-registered hypothesis (notes.md, written before any run)
H1: weighting the 5-day reversal signal by the cross-sectional volatility regime
(`S = -ret5 * volpct`, direction +1) positively predicts 5-day open(t+1)->open(t+6)
returns, with reversal stronger in high-volatility names.

## Results (CSI500 member-only panel, 2022-2023, 484 dates x 729 instruments)

| Signal | days | mean RankIC | NW t10 | p | 2022 IC | 2023 IC | high-vol-day IC | low-vol-day IC |
|---|---|---|---|---|---|---|---|---|
| Vol-weighted reversal (primary, exp-001) | 468 | +0.01168 | 1.043 | 0.297 | +0.0207 | +0.0028 | +0.0244 | +0.0001 |
| Plain reversal -ret5 (baseline, exp-002) | 473 | +0.01091 | 0.903 | 0.366 | +0.0256 | -0.0038 | +0.0245 | -0.0056 |

## Verdict: **insufficient** (applied mechanically)
Direction +1; mean is positive as hypothesized but p = 0.297 > 0.05 (and |t10| < 1.96),
so the three gates (days>=100 AND |mean|>=0.01 AND p<=0.05) are not all met.
This is absence of support, NOT falsification: a significant opposite-sign result
would be required for `opposes`.

## Findings on the regime question (exploratory, not significant)
1. **Regime effect exists in point estimates, consistently**: on high-volatility days the
   daily RankIC is ~+0.024 for BOTH signals, vs ~0 (vol-weighted) or negative (plain) on
   low-volatility days. This replicates the classic finding that short-term reversal
   concentrates in high-volatility states.
2. **Incremental value of vol-weighting is small but directionally positive**: mean IC
   +0.01168 vs +0.01091, t10 1.04 vs 0.90, and it removes the 2022/2023 annual sign flip
   (both years positive) that the plain reversal shows. Not statistically decisive here.
3. **Stability is weak**: the primary signal's IC halves from 2022 (+0.021) to 2023 (+0.003);
   the baseline flips sign in 2023. Neither is stable enough to trust out-of-period.

## Why the negative evidence may be valid
- The test was pre-registered with a fixed signal, fixed horizon, fixed direction, and a
  fixed stopping budget, so the null is not an artifact of specification search.
- Power is reasonable: 468-473 valid days and ~233k valid cells; a true IC of the
  commonly reported magnitude (~0.02-0.03 with t~2-3) would likely have been detected.
  The observed t~1 bounds any true effect to roughly IC < ~0.03 at this sample size.
- Regime conditioning was measured two independent ways (cross-sectional vol percentile
  weighting and day-level vol-regime split) and both point the same direction, so the
  "insignificant overall" conclusion is not due to a mis-specified regime variable alone.

## Stopping reasons
- Pre-registered budget: at most 3 evaluate.py runs; after 2 runs (primary + baseline)
  the decision table outcome was already determined (p > 0.05 for both). A third
  refinement run could only have been significance-fishing (t10 ~1.0 vs the 1.96 gate),
  so exploration stopped by rule, not by fatigue.

## Limitations
- Only 2022-2023, one market (CSI500 members), one horizon (5d, open-to-open); regime
  effects may differ in other periods/horizons.
- vol20 uses min_periods=10, so the first ~10 days of each listing are NaN (nan_rate 3.2%);
  no imputation was applied, per instructions.
- Two archived trials; any multiple-comparison correction would only weaken the already
  insignificant p-values.
- Exploratory evidence only - no performance or tradability claims are made.
