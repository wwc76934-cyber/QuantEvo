# Report: Liquidity-Instability Factor (residualized CV of daily amount)

## Hypothesis (pre-registered in notes.md before evaluation)
High instability in trading liquidity — operationalized as the 20-day
coefficient of variation (std/mean) of daily trading amount — reflects
episodic liquidity withdrawal and speculative, inattentive flow. Such states
were hypothesized to predict LOWER five-day forward returns (expected daily
RankIC negative; assigned direction -1).

## Factor construction (`factor.py`)
1. `liq_cv = rolling_std(amount, 20, min_periods=10) / rolling_mean(amount, 20, min_periods=10)`
2. Incrementalization: each day, `liq_cv` is cross-sectionally regressed (OLS
   with intercept) on two baselines — 20-day return volatility (basic
   volatility) and past 5-day return (reversal). The traded signal is the
   residual, so any measured IC is by construction incremental to volatility
   and reversal.
3. Masked to tradable, CSI500-member observations; NaN where inputs are NaN;
   no imputation; no file access in `compute`.

## Result (evaluate.py, run exp-001)
- days = 468, mean daily RankIC = **+0.00079**, Newey-West t(10) = 0.0871,
  two-sided p = 0.931, annual mean IC: 2022 = -0.0243, 2023 = +0.0255.
- Quintile spread Q5-Q1 = +0.0003 (essentially flat monotonicity).
- Volatility regimes: high-vol days mean IC = -0.0208, low-vol days = +0.0215.
- Baseline rank correlations of the residual: vol10 = -0.034, ret5 = -0.078,
  amount12 = -0.119 (residualization worked; the signal is not the baselines).

## Verdict: `insufficient` (per the mechanical decision table)
days >= 100, but |mean| = 0.00079 < 0.01 and p = 0.93 > 0.05. This is a
precise null, not a sign flip: the point estimate is actually weakly positive
(opposite to the hypothesized direction) but statistically indistinguishable
from zero. No post-hoc sign flip was applied.

## Stability across regimes/years
The factor is NOT stable: the annual mean IC flips sign between 2022
(-0.024) and 2023 (+0.026), and the regime split flips sign (negative in
high-volatility regimes — weakly consistent with the hypothesis — but
positive in low-volatility regimes of similar magnitude). The two effects
cancel, yielding the overall null. There is no regime in which the signal is
individually significant, so no defensible conditional claim can be made.

## Extreme signals vs. the economic narrative
The top-decile quadrant analysis shows the dominant quadrant is
"price_down_vol_down" (37.8% of top-decile cells), i.e., the most
liquidity-unstable names most often exhibit falling prices on falling volume.
Under the pre-registered narrative (liquidity withdrawal precedes price
declines), one might read this as narratively consistent; however, the
corresponding quintile mean 5-day returns are flat across Q1-Q5
(spread +0.0003), so the narrative pattern in the extremes does not translate
into differential forward returns. This is at most anecdotal, not evidence.

## Why this negative evidence is valid
- The test was pre-registered (hypothesis, expected sign, falsifier written
  before any evaluation); the factor was not selected from a search over
  variants after seeing results.
- The falsification criterion was stated in advance: only a significantly
  positive mean IC would refute the hypothesis. What we observed instead is a
  precise null — absence of support, which the decision table correctly maps
  to `insufficient`, never `opposes`.
- A null after residualizing against volatility and reversal is informative:
  it shows the liquidity-instability concept carries no incremental
  directional information beyond those baselines in this panel, even though
  the raw baselines themselves are correlated with returns (amount12 rank
  corr -0.119 with the residual highlights the baselines' own signal).

## Limitations
- Exploratory evidence only; no performance claims.
- Single operationalization of "liquidity instability" (CV of amount, 20d
  window, min 10 obs). Other windows or measures (e.g., |Δlog amount|,
  volume-based CV, Amihud variability) were not tested; the null applies to
  this measure, not the entire concept.
- 2022-2023 CSI500 member panel only; regime coverage is limited to two
  years, and the year/regime sign flips mean longer-horizon stability is
  unidentifiable from this data.
- Residualization removes linear exposure to volatility and reversal only;
  nonlinear or interaction effects are not controlled.
- trials = 1 (one archived evaluate.py run; no debug/retry runs were needed).
