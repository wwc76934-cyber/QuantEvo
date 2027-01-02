# Report: Amount / trailing 12-session mean amount (direction +1)

## Factor definition
`factor(t, i) = amount(t, i) / mean(amount(t-11..t, i))`, where the mean is the
trailing 12-session arithmetic mean **including today**, computed with a
rolling window of 12 and `min_periods=12`. A session with fewer than 12 valid
(non-NaN) observations in its window is NaN; inactive observations stay NaN.
No imputation. `inf` from a zero-mean window is mapped to NaN.

## Result (1 archived evaluate.py run, exp-001-94849d60)
| metric | value |
|---|---|
| days | 467 |
| mean daily RankIC | **−0.00661** |
| Newey-West t (lag 10) | −0.7984 |
| two-sided p | 0.42464 |
| annual mean IC | 2022: −0.0084, 2023: −0.0049 |

## Verdict: `insufficient`
Directional support requires ALL three gates: days ≥ 100 AND |mean| ≥ 0.01
AND p ≤ 0.05. Here days = 467 passes, but |mean| = 0.00661 < 0.01 and
p = 0.425 > 0.05. The point estimate is also opposite in sign to the assigned
direction (+1), but an insignificant opposite-sign result is a null, not
falsification — `opposes` is reserved for statistically significant
opposite-sign evidence. Applied mechanically per the decision table:
**insufficient**.

## Why the negative evidence may still be valid (honest null)
- The test had adequate power: 467 evaluation days and 232,160 valid cells
  (NaN rate 3.6%, post-65d tradable coverage 98.8%). A true effect of the
  hypothesized size (|IC| ≈ 0.01) would likely have surfaced; the observed
  |t| = 0.80 is far from significance.
- The null is consistent across sub-periods (both 2022 and 2023 mean IC are
  negative and small) and across volatility regimes (high-vol −0.0092,
  low-vol −0.0052), so it is not driven by one regime.
- Quintile 5-day returns are essentially flat across the factor (Q5−Q1
  spread ≈ +0.00001), i.e. no monotone return ordering in either direction.
- Diagnosis: the factor is rank-identical to raw `amount12`
  (baseline rank correlation = 1.0) because dividing by a positive constant
  within each instrument's own trailing window does not change cross-sectional
  rank ordering much — the signal is just "high absolute traded value", which
  shows no reliable positive 5-day return prediction here. Its strong
  correlation with ret5 (0.36) suggests it mostly proxies recent activity,
  not directional return.

## Limitations
- Exploratory evidence only; no performance claims. Single panel
  (CSI500 members, 2022–2023), single horizon (5 days), one factor
  specification.
- The factor is undefined for the first 11 sessions of each instrument's
  history and wherever the trailing window has < 12 valid observations
  (NaN rate 3.6%).
- Newey-West lag 10 with daily data; other lag choices could shift p slightly,
  but not enough to cross the 0.05 gate given |t| ≈ 0.8.
- One archived run; no specification search was performed, so there is no
  multiple-testing inflation in this number — but also no robustness variants
  tested.
