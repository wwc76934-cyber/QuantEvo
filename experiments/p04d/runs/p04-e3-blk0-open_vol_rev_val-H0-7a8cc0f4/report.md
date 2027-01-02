# Report — Volatility-Conditioned Short-Term Reversal (CSI500, 2022–2023)

## Pre-registered hypothesis (notes.md, written before any IC was computed)
Reversal is amplified by volatility. Operationalized as the leak-free daily signal
`s_t = z(-ret5_t) * z(vol20_t)` (cross-sectional rank z-scores; ret5 = 5-day past
return on hfq close; vol20 = std of last 20 daily returns, min 15 obs), direction +1:
higher signal should predict HIGHER 5-day forward returns `open(t+6)/open(t+1)-1`.
Decision rule fixed ex ante: ≥100 days, |mean RankIC| ≥ 0.01, two-sided p ≤ 0.05
(Newey-West, 10 lags), mean > 0 → "supports". No flipping after seeing results.

## Leak-freeness
All inputs at day t use information up to the t close (close_{t-5..t}, returns up to t).
The evaluator's forward window starts at open(t+1), so there is no overlap. No
imputation: missing closes/insufficient history propagate as NaN; tradable and
in_csi500 masks (==1) further restrict to eligible names. compute() touches no files.

## Primary result (trial 1, archived exp-001-7a6a9ecc)
- days = 463, mean daily RankIC = **+0.01571**, NW t(10) = **2.91**, p = **0.0036**
- Annual mean IC: 2022 = +0.0123, 2023 = +0.0190 → sign-stable across both years
- Quintile spread Q5−Q1 = +0.00227 per 5 days; coverage 98.6% post-65d
- All pre-registered thresholds met → verdict **supports** the assigned direction +1.

## Incremental value (trial 2, archived exp-002-e5144f2c: plain reversal z(-ret5))
- days = 473, mean = +0.01091, NW t = 0.90, **p = 0.366 (not significant)**
- Year-split: 2022 = +0.0256, 2023 = **−0.0038** → sign-unstable
- Day-level regime split: high-vol days IC = +0.0245, low-vol days IC = −0.0056
The vol-scaled interaction roughly doubles the mean IC, turns an insignificant,
year-unstable effect into a significant, year-stable one, and equalizes performance
across day-level volatility regimes (primary signal: +0.0153 high-vol days vs
+0.0165 low-vol days). Volatility scaling therefore adds genuine incremental value;
unconditional 5-day reversal alone is weak in this market/period.

## Negative / inconclusive findings (stated plainly)
1. **Mechanism nuance (inconclusive):** the pre-registered story was "reversal is
   strongest among high-volatility losers". The primary run's day-level regime split
   shows almost no difference (0.0153 vs 0.0165), and the top signal decile is
   dominated by price-down/vol-down names (51.0%) rather than price-down/vol-up
   (26.5%). The data support "vol-scaling stabilizes reversal", not specifically
   "high-vol losers reverse hardest". The amplification mechanism as originally
   worded is not confirmed.
2. **Negative evidence on unconditional reversal:** plain 5-day reversal has
   insignificant mean IC (p = 0.37) and flips sign across years — valid negative
   finding for 2022–2023 CSI500 at this horizon.
3. Exploratory evidence only; no performance claims (no costs, no capacity analysis).

## Why the negative evidence is valid
Both signals were fully specified before evaluation; inputs are point-in-time with no
imputation; the test has real power (463 daily observations, ~500-name cross section,
NW-corrected t); the decision rule and direction were fixed ex ante and not changed
after seeing results; both runs are archived with code hashes and result fingerprints,
making the negative result on plain reversal reproducible rather than cherry-picked.

## Stopping reasons
The pre-registered stopping rule was reached: one primary run plus the incremental
diagnostic (a second diagnostic, low-vol-only reversal, was unnecessary because the
primary run already returned the day-level regime split). Stability (H2: both years
positive) and incremental value (H3: vs plain reversal) are answered. No further
signal iteration was performed; any redesign would require a new pre-registration.

## Limitations
Single market and two-year window; RankIC is a rank statistic (no magnitude info);
simple vol estimator (20d std); multiple-testing risk is mitigated by pre-registration
but two trials were run; results are exploratory and may not persist out of sample.
