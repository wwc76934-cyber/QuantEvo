# Sealed research plan (written before any data inspection)

## Question
In the dynamic CSI500 universe, does a recent upper-shadow (upper wick) characteristic have
joint five-day predictive and tradable value, after stripping the cross-sectional linear
influence of the past five-day close-to-close return (ret5)?

## Economic hypothesis and sign
An upper shadow is the part of the intraday range that was given back: the close sits below
the high. A long upper shadow on a recent bar means sellers absorbed buying pressure at the
high — supply overhang / failed breakout. Under short-horizon reversal and liquidity-provision
logic, stocks whose recent bars show large upper shadows should underperform over the next
five trading days. Therefore the primary signal is defined so that a HIGHER value means a
LARGER recent upper-shadow burden, and the predicted Rank IC sign is NEGATIVE.

## Primary formula (causal, as-of t)
For each security and date t, over the trailing window of the last 20 trading days
(t-19 .. t), using adjusted hfq_high, hfq_low, hfq_close:

  upper_shadow_i = (hfq_high - max(hfq_open, hfq_close)) / (hfq_high - hfq_low)

with the denominator guarded (if high == low, shadow = 0). Daily upper-shadow ratio is
clipped to [0, 1]. The primary factor is the 20-day mean of this ratio:

  US20(t) = mean over the last 20 days of upper_shadow

Higher US20 = persistent upper-shadow supply. Predicted sign: negative Rank IC with the
forward 5-day return.

## Target and evaluation
Target: open(t+6)/open(t+1) - 1 (five-day forward return, evaluated only as-of t).
Universe: dynamic CSI500, cross-section restricted to in_csi500 == 1 AND tradable == 1 on
date t (current active cross-section only, no future filters). All variants share the same
common mask, matched history and missingness handling.

## Windows
IC sample 2010-2025. Periods: early 2010-2016, mid 2017-2021, late 2022-2025.
Backtest: TS-CSNet V2, 2017-2025, biweekly, Top50, costs at 0x/1x/2x.

## Matched experiment (challenge)
The challenge is a one-variable cross-sectional OLS residualization of the primary factor
against the specified nuisance ret5 (past five-day close-to-close return), with intercept,
on the same dates and the same mask. It asks whether the upper-shadow signal survives after
removing the linear cross-sectional effect of recent momentum/reversal.

## Selection policy
Evaluate main first, then challenge. Always select main (the precommitted primary). No post
hoc sign changes, no alternate picks, no unstated gates.

## Fixed joint rule (all must hold; any failure rejects the JOINT proposition)
1. Primary five-day mean Rank IC >= 0.01 (in the predicted negative direction, i.e. the
   signed IC magnitude criterion applied to the precommitted sign).
2. NW t(10) >= 2 on the primary mean Rank IC.
3. All three period ICs (early/mid/late) positive in the predicted direction.
4. partial_ic (size, industry, beta) positive with t >= 2.
5. full_ic (size, industry, low_turn60, vol10, ret5, WITHOUT beta) positive with t >= 2.
6. Annual excess strictly positive at both 1x and 2x cost.
7. Task-specific extra condition: challenge mean_ic positive AND challenge nw_t10 >= 2.

Neither partial nor full IC is portfolio risk neutralization; ex post beta is not causal
attribution. A missed hurdle rejects the joint proposition but is not a statistical rejection
of a population null. All data are historical in-sample.
