# Sealed research notes (written before any evaluation)

## Question
In the dynamic CSI500 universe, does the *coordination* between trading activity and price trend carry
cross-sectional predictive value for forward returns?

## Economic hypothesis (sign)
Activity alone (turnover level) is ambiguous: high turnover can be speculative churn or genuine
information arrival. Trend alone (recent return) is a momentum/reversal signal that is well known.
The hypothesis is that **activity is informative only when it confirms the direction of the price
trend**: stocks whose turnover is rising while their price trend is up (accumulation under
participation) should outperform, and stocks whose turnover is rising while their price trend is
down (distribution under participation) should underperform. Conversely, quiet stocks (falling
turnover) should carry little trend information. Hence the primary signal is a *signed* interaction:

    signal = z( trend ) * z( activity )

with **positive** expected sign: higher signal -> higher forward return.

Definitions (all as-of t, causal, no future data):
- trend_t = ret5_t = hfq_close_t / hfq_close_{t-5} - 1   (5-session price trend)
- activity_t = log( mean( turn_{t-4..t} ) ) - log( mean( turn_{t-24..t-5} ) )
  i.e. the log ratio of the 5-day mean turnover to the prior 20-day mean turnover
  (turnover acceleration / participation change). Guard: both means must be > 0 and finite.
- z(.) = cross-sectional z-score (demean, divide by cross-sectional std with ddof=1) computed
  **within the active cross section on date t only**, after masking. If the cross-sectional std
  is 0 or the count of valid names < 20, the signal is NaN on that date (degenerate -> NaN, not 0).
- signal = z(trend) * z(activity). NaN where either input is NaN.

## Universe and mask
Dynamic CSI500: keep names with in_csi500 == 1 AND tradable == 1 on date t (current active cross
section only). The same common mask is applied to all variants (main, challenge, controls).
Missing inputs stay NaN; they are never filled with zero. Forward target:
hfq_open_{t+6} / hfq_open_{t+1} - 1, evaluated only where both endpoints are tradable and in the
active cross section (the harness handles the target; the factor only uses information up to t).

## Windows
- Signal lookbacks: trend 5 sessions; activity 5-day mean vs prior 20-day mean (t-24..t-5).
- IC evaluation 2010-2025; early 2010-2016, mid 2017-2021, late 2022-2025.
- Backtest: TS-CSNet V2, 2017-2025, biweekly, Top50, costs at 0x/1x/2x.

## Matched experiment / challenge (falsification control)
The claim is that the *interaction* (coordination) adds information beyond its two ingredients.
Challenge = the same construction with the interaction removed, i.e. the **additive** combination
of the two standardized ingredients with the same mask, dates and scaling:

    challenge = z(trend) + z(activity)

If the coordination story is right, the interaction (main) should retain positive Rank IC and
NW t(10) >= 2 while the additive control (challenge) is weaker; if the additive control is at
least as strong, the "coordination" interpretation is not supported and the result is just the
sum of a trend and an activity effect. Both are evaluated on identical dates and mask.

## Selection policy
Only two roles are evaluated: main (interaction) and challenge (additive control). No other
variants, no sign changes, no window changes after seeing results. The main factor is frozen
before the challenge is run and is the only candidate for selection and backtest.

## Exact joint rule (fixed, no unstated gates)
The primary proposition is supported only if ALL of the following hold:
1. primary five-day mean Rank IC >= 0.01;
2. NW t(10) of the daily Rank IC series >= 2;
3. all three period ICs (early, mid, late) strictly positive;
4. partial IC (residual after size, industry, beta) positive with t >= 2;
5. full IC (residual after size, industry, low_turn60, vol10, ret5, without beta) positive with t >= 2;
6. annual excess return strictly positive at both 1x and 2x costs;
7. challenge mean IC positive AND challenge NW t(10) >= 2 (the discriminating control must itself
   retain positive signal).
Any failure rejects the joint proposition. A missed hurdle is not a statistical rejection of a
population null. No post hoc sign changes or alternate picks.
