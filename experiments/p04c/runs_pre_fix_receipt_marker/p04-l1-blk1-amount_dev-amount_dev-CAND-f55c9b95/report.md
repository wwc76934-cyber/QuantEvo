# Report: Relative traded-value spike (amount / trailing 12-session mean)

## Factor definition
`factor(t, i) = amount(t, i) / mean_{k=0..11} amount(t-k, i)`

- Trailing 12-session arithmetic mean **includes today** (`rolling(12, min_periods=12)`).
- A full window of 12 valid (non-NaN) amount observations is required; otherwise the
  factor is NaN. No imputation anywhere; inactive observations stay NaN.
- Output is a float DataFrame with exactly the same axes (dates x instruments) as the
  input wide frames.

## Pre-registration
- Assigned direction: **+1** (high relative traded value predicts HIGHER future returns).
- Decision rule (fixed before evaluation): directional evidence requires >= 100 valid days,
  |mean daily RankIC| >= 0.01, and two-sided normal p <= 0.05 against the assigned direction.
- Decision recorded before seeing results: `supports`.

## Result (evaluate.py, horizon = 5, run exp-001-f96b3367)
| Statistic | Value |
|---|---|
| Valid days | 467 |
| Mean daily RankIC | **-0.00661** |
| Newey-West t (lag 10) | **-0.7984** |
| Two-sided p | **0.4246** |
| Annual mean IC | 2022: -0.0084, 2023: -0.0049 |
| Coverage | 484 dates x 729 instruments, 98.8% tradable coverage post-65d |

## Verdict: `insufficient`
The evidence does **not** support the assigned +1 direction:

1. The mean RankIC is **negative** (-0.00661), i.e. the point estimate points the opposite
   way to the hypothesis, but it is an order of magnitude below the |mean| >= 0.01
   evidence threshold.
2. The Newey-West t of -0.80 (p = 0.42) is statistically indistinguishable from zero, so we
   cannot even claim a reliable *negative* relation, let alone a positive one.
3. Both years agree in sign (weakly negative), so the null result is not an artifact of one
   subperiod; high- and low-volatility regimes are likewise both slightly negative
   (-0.0092 / -0.0052).
4. Quintile spread Q5 - Q1 is essentially zero (1e-5), confirming no monotone return
   structure across the factor.

## Why negative evidence may be valid here
- The test was pre-registered with a fixed direction (+1) and a fixed decision rule; the
  evaluation used the harness's standard paired daily rank IC and Newey-West correction,
  so the null finding is a genuine test outcome, not a specification chosen after peeking.
- A failure to reject is informative: with 467 daily observations, the design had
  reasonable power to detect effects at the |IC| >= 0.01 scale; the observed |IC| of 0.007
  with t = -0.8 means any true positive effect is small and was not realized in this panel.
- The factor is economically a *turnover-spike / liquidity* signal. Its rank correlation
  with the amount-level baseline is 1.0 (and 0.36 with 5-day momentum), so this result is
  consistent with the well-documented weakly negative cross-sectional liquidity premium in
  A-shares over 2022-2023: high-turnover names did not outperform; if anything they
  slightly underperformed. Negative or null evidence here aligns with that prior and
  guards against the common fallacy of equating "activity" with "alpha".

## Limitations
- **Exploratory only**: a single panel (CSI500 members, 2022-2023), single horizon (5 days),
  single factor specification. No performance claims are made or implied.
- One archived evaluation run (trials = 1); no multiple-testing correction is needed for
  this claim, but the result should not be generalized outside this sample.
- The factor is nearly rank-equivalent to the raw amount level (baseline rank corr 1.0),
  so this test cannot separate a "spike" effect from a pure size/liquidity-level effect;
  a deflated (e.g., amount / mean12 minus amount-level-neutralized) variant would be
  needed for that question.
- Rank IC with paired daily ranks is robust to outliers but the signal distribution is
  highly skewed (q95 = 1.87), so magnitude-based (non-rank) tests could differ.
- Inactive observations are NaN and were not imputed; coverage post-65d is 98.8%, leaving
  a small set of missing cells that could marginally affect daily ranks.
