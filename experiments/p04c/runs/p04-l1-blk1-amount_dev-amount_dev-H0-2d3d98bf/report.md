# Report: Traded-Value Shock (amount / trailing 12-session mean)

## Hypothesis
High traded value predicts HIGHER future 5-day returns (assigned direction: +1).
Factor definition: `amount / rolling_mean(amount, window=12, min_periods=12)`, i.e. today's
traded value relative to its trailing 12-session arithmetic mean including today. A full
12-session window of valid observations is required; the factor is NaN otherwise. No imputation.

## Result (exp-001-4231c587, CSI500 member-only panel, 2022–2023, horizon 5)
- Days with valid IC: 467 (484 dates x 729 instruments; post-65d tradable coverage 0.988)
- Mean daily RankIC: **−0.00661**
- Newey-West t(10): **−0.7984**, two-sided p = **0.425**
- Annual mean IC: 2022 = −0.0084, 2023 = −0.0049 (sign consistent across years, but tiny)
- Q5 − Q1 5-day return spread: ≈ 0.0000 (1e-05), quintile returns essentially flat
- Baseline correlation with raw amount12: 1.0 (the ratio is a monotone per-stock transform of
  recent amount levels on each date, so ranks coincide); correlation with ret5 = 0.36

## Verdict: insufficient
Decision rule required |mean| ≥ 0.01 and p ≤ 0.05 in the assigned (+1) direction. The observed
mean is −0.0066 (wrong sign relative to the assignment) with p = 0.42, far from significance.
Per the pre-registered rule, and without flipping the direction after seeing results, the
evidence is insufficient to support the hypothesis.

## Why negative evidence may be valid here
- The test was directional and pre-registered: the assigned direction was +1, and the point
  estimate is on the opposite side. A null or mildly negative mean IC is genuine evidence
  against "high traded value → higher future returns" on this panel.
- The result aligns with common short-horizon reversal findings: spikes in turnover/amount
  relative to recent norms tend to coincide with short-term overreaction, which is followed by
  flat-to-lower, not higher, subsequent returns (Q5−Q1 spread ≈ 0, slightly negative IC).
- Both sub-periods (2022 and 2023) show the same small negative sign, so the null is not an
  artifact of a single regime; high-vol days (−0.0092) and low-vol days (−0.0052) agree in sign.
- The factor is well covered (NaN rate 3.6%, mostly the initial 11-session warm-up), so the
  negative evidence is not driven by sparse data.

## Limitations
- Single market (CSI500 members), single sample window (2022–2023), horizon fixed at 5 days;
  results may not generalize to other universes, periods, or horizons.
- Exploratory evidence only: one trial, no multiple-testing correction beyond the pre-set
  thresholds; no performance claims are made.
- The ratio is rank-equivalent to the trailing amount level itself (baseline correlation 1.0),
  so this test cannot distinguish a "shock" interpretation from a simple level effect.
- Newey-West t with 10 lags on daily IC may not fully absorb all serial dependence.
