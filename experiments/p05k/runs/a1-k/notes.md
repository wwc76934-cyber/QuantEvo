# Sealed research plan (written before any evaluation)

## Question
Dynamic CSI 500: can a recent upper-shadow (long upper wick) characteristic pass a joint
five-day prediction AND tradability screen? The primary formula is fixed here and is not
changed after seeing evidence.

## Economic hypothesis and sign
A long upper shadow on a daily bar means price probed higher intraday and closed well below
the high: supply met the rally. In a retail-heavy, attention-driven mid-cap universe
(CSI 500), repeated upper shadows over the last five sessions are read as a distribution /
overhead-supply signature: sellers absorb strength. Hypothesis: stocks with a LARGER
recent upper-shadow share subsequently underperform over the next five sessions.
Sign: NEGATIVE. Primary factor = minus the mean upper-shadow ratio, so that a HIGHER
factor value predicts HIGHER forward return. Direction is fixed: long high factor values.

## Formula (causal, as-of t, vectorized)
For each session s and stock i with valid hfq_high, hfq_low, hfq_close and hfq_open:
  rng   = hfq_high - hfq_low
  upper = hfq_high - max(hfq_open, hfq_close)      (upper shadow length)
  ratio = upper / rng   where rng > 0, else NaN (data NaN stays NaN, never zero)
  ratio is clipped to [0, 1] only as a numerical guard (it is bounded by construction).
Primary signal at date t:
  shadow5 = mean of ratio over the last 5 sessions t-4..t (min_periods = 5, all five
            must be valid; no fill)
  factor  = -shadow5
Scaling: none beyond the sign; factor is a float64 value in [-1, 0].

## Universe and mask
At each date t: in_csi500 == 1 AND tradable == 1 (both, current active cross section only).
Signal requires the 5-session window to be fully valid; forward target requires tradable
endpoints t+1 and t+6 (handled by the evaluator). Missing values are preserved as NaN.
All variants (primary, partial, full, challenge) share the same dates, mask and history.

## Target
open(t+6)/open(t+1) - 1 on adjusted open, evaluated only as-of t.

## Windows
IC 2010-2025; early 2010-2016, mid 2017-2021, late 2022-2025. BT 2017-2025 biweekly Top50.

## Matched experiment (challenge)
One-variable cross-sectional OLS residualization of the frozen primary factor on ret5
(adjusted close / adjusted close shifted 5 sessions - 1) with intercept, same dates and
same mask, per date. Residual is the challenge signal. No other variable is removed.
This isolates the part of the upper-shadow signal not linearly spanned by the past
five-day close return. It is a linear residual, not a claim of independence or causality.

## Selection policy
Only two roles: main (primary) and challenge (matched residual). Select main always.
No alternate sign, window or formula is tried.

## Exact joint rule (fixed)
Primary five-day mean Rank IC >= 0.01 AND NW t(10) >= 2, all three period ICs positive,
partial_ic and full_ic both positive with respective t >= 2, annual excess at both 1x and
2x strictly positive, AND challenge mean_ic positive AND challenge nw_t10 >= 2.
Any failed gate rejects the joint proposition. No post hoc changes.
