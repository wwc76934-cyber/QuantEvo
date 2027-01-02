# Report: High traded value as a predictor of future returns

## Factor definition

`factor = amount_t / mean(amount_{t-11..t})`, where the trailing mean is an
arithmetic mean over the last 12 sessions **including today**. A full
12-session window of valid observations is required: `rolling(12,
min_periods=12)` yields NaN when fewer than 12 valid observations exist, so
gaps (inactive observations, which are NaN in the panel) propagate as NaN and
nothing is imputed. Output is a float DataFrame, dates x instruments, same
axes as the input frames.

## Assigned direction

+1: high relative traded value should predict HIGHER future returns
(volume/turnover spikes as attention or momentum signal).

## Results (5-day horizon, open(t+6)/open(t+1)-1, paired daily ranks)

| metric | value |
|---|---|
| days | 467 |
| mean daily RankIC | -0.00661 |
| Newey-West t (lag 10) | -0.798 |
| two-sided p | 0.425 |
| annual mean IC 2022 | -0.00838 |
| annual mean IC 2023 | -0.00488 |

## Verdict: insufficient

The pre-registered thresholds for directional evidence were: at least 100
days, |mean| >= 0.01, and two-sided normal p <= 0.05, compared against the
assigned direction (+1). The result fails all three substantive checks:

- The mean RankIC is negative (-0.0066), i.e. the point estimate runs
  **opposite** to the assigned direction, but its magnitude is below the
  0.01 threshold.
- The Newey-West t of -0.80 (p = 0.42) is far from significance, so the
  negative point estimate is statistically indistinguishable from zero.
- Both calendar years show the same small negative sign, but neither is
  meaningful in magnitude.

Because the estimate is neither significantly positive (supporting the
hypothesis) nor significantly negative (which would justify "opposes"), the
correct verdict is **insufficient**: the experiment cannot establish a
directional effect.

## Why negative evidence may be valid here

Negative evidence is valid evidence about the hypothesis as stated. The
claim under test is directional (+1); the data produce a point estimate that
is not only not positive but slightly negative, with an uncertainty band
(t = -0.80, p = 0.42) that comfortably includes zero. This rules out a
meaningfully positive effect of the size the thresholds demand: with 467
days, effects of |IC| >= 0.01 would typically have produced |t| well above
what is observed. Failing to confirm the assigned direction — despite an
adequate sample of days and a clean, pre-specified construction with no
imputation — is informative: turnover spikes relative to their trailing
level do not appear to be a usable positive return signal at this horizon in
this universe. The slightly negative sign is consistent with the known
literature pattern that short-term liquidity/turnover surges often coincide
with subsequent underperformance, but we do not claim that direction either,
since it does not reach significance.

## Limitations

- Single universe (CSI500 members) and single period (2022-2023); results may
  not generalize to other markets or regimes.
- One specification and one horizon (5 days); no multiple-testing correction
  was needed (trials = 1), but also no robustness across horizons was run.
- The ratio uses today's amount in both numerator and denominator, so it is
  bounded by construction; a version using only lagged information in the
  denominator would be slightly different but was not tested.
- RankIC with paired daily ranks measures cross-sectional ordering only;
  magnitude of returns is not modeled.
- Exploratory evidence only; no performance claims are made.
