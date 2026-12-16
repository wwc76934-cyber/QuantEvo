# Falsification report: incremental value of liquidity instability beyond vol10 and ret5

## Hypothesis (assigned direction -1)
Prior P04-b experiments reported negative RankIC (~-0.025, t ~ -3.0) for 10d log-amount
volatility and 20d amount CV (higher liquidity instability -> LOWER 5-day returns).
This experiment tests whether that instability signal carries **incremental** predictive
information beyond the standard conditioning variables vol10 (10d return volatility) and
ret5 (5d reversal). Direction -1: higher residual instability should predict lower 5-day
returns.

## Design (leak-free, fixed a priori)
`factor.py::compute(data)`:
- Raw instability = mean of cross-sectional z-scores of (a) 10d std of log(amount) and
  (b) 20d CV of amount; both components required, no imputation, NaN preserved for gaps.
- Each day, an intercept OLS residualizes instability on [vol10, ret5] cross-sectionally
  (min 30 names); the residual is re-standardized. The signal therefore contains only
  instability information orthogonal to vol10 and ret5.
- All inputs use data up to and including day t; the evaluation target is
  open(t+6)/open(t+1)-1. No file access, no future data inside `compute`.

## Signed receipt (exp-001-d05a02c6, verified)
- days = 459 (>= 100), coverage valid (484 dates x 729 instruments, post-65d tradable
  coverage 0.981, cell NaN rate 0.059)
- **mean daily RankIC = +0.00013, Newey-West t(10) = 0.015, two-sided p = 0.988**
- Annual mean IC: 2022 = -0.0207, 2023 = +0.0198 (sign flip across years)
- Volatility regimes: high-vol days (n=229) mean IC = -0.0174; low-vol days (n=229)
  mean IC = +0.0173 (sign flip across regimes)
- Quintile mean 5d returns are flat (Q1 -0.00127 ... Q5 -0.00124); Q5-Q1 spread = +0.00003
- Baseline rank correlations of the signal: vol10 -0.0203 (orthogonal by construction),
  ret5 -0.083, amount12 -0.1241
- Top-decile quadrant semantics: dominant quadrant "price_down_vol_down" (shares 0.377
  price_down/vol_down, 0.331 price_up/vol_up) — the extreme decile is not a coherent
  "illiquidity-shock" cohort

## Verdict: opposes (effect falsified as an incremental signal)
The decision rule was fixed in advance: support direction -1 only if mean RankIC <= -0.01
with p <= 0.05 and >= 100 days. The result is a precise null: mean IC = +0.00013
(t = 0.015, p = 0.988) over 459 days. The falsification attempt **succeeded**:

1. **Redundancy**: once residualized against vol10 and ret5, liquidity instability retains
   essentially no rank information about 5-day returns. The prior P04-b negative IC is
   plausibly absorbed by standard volatility and short-term reversal conditioning —
   unstable-amount names are largely the same cohort as high-vol10 / recent-loser names.
2. **Instability of the effect**: even before residualization questions arise, the annual
   IC flips sign (-0.021 in 2022 vs +0.020 in 2023) and the high/low-vol regime ICs flip
   sign (-0.017 vs +0.017). A real incremental predictor should not reverse sign across
   both splits of a 2-year panel.
3. **No extreme-decile structure**: quintile mean forward returns are flat and the Q5-Q1
   spread is ~0; the top decile does not behave like a distressed-liquidity cohort
   (dominant quadrant is price_down_vol_down, nearly tied with price_up_vol_up).

## Why this negative evidence can be valid
- The test was well-powered for the claimed effect size: 459 daily cross-sections
  (~226k valid cells); a true IC of -0.025 with this sample would typically produce a
  clearly negative t. Instead the point estimate is dead zero with t = 0.015.
- The design was pre-committed (direction, threshold, and decision rule registered in the
  archived run before seeing results; no flipping after the fact).
- The null is not "we found nothing": regime sign-flips and flat quintiles are affirmative
  evidence **against** a stable incremental effect, not mere absence of signal.
- Leak-freeness was structural (rolling windows end at t; residualization is per-day
  cross-sectional), so the null is not an artifact of look-ahead removal gone wrong.

## Limitations
- Single 2-year CSI500 member-only panel; results may not generalize to other markets or
  the 2024+ regime. The 2022/2023 sign flip means a longer sample could differ, but within
  this panel the incremental effect is unstable as well as absent.
- Residualization uses OLS on cross-sectional z-scores; a nonlinear (e.g., rank or
  interaction) conditioning could in principle leave different residual information, though
  the flat quintile profile makes a strong nonlinear effect unlikely.
- Harness policy withheld exploratory stdout and derived diagnostics, so baseline
  correlations, regime splits, and decile semantics reported here come from the signed
  receipt rather than from my own unblinded inspection. Two exploratory diagnostic runs
  produced no usable output and did not influence the design (trials = 1 signed run).
- Exploratory evidence only; no performance claims are made.
