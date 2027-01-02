# Pre-registered research note (sealed)

## Question
In the dynamic CSI 500 universe, does the overnight gap of a stock predict its subsequent
intraday (open-to-open) return? Central proposition: a signed overnight-gap factor has
positive five-day mean Rank IC and survives the joint screening rule.

## Economic hypothesis and sign
Overnight gaps reflect information that arrives outside the continuous session (news,
earnings, foreign/after-hours flow). Under slow information diffusion and attention
limits, a positive overnight gap should be followed by continuation in the next few
sessions, because the market under-reacts to the gap. Direction: **positive** (larger
overnight gap -> higher forward return). The competing view is over-reaction/reversal
(negative sign); we pre-register positive and do not flip.

## Formula (primary, signed)
For each stock i and date t (all on the adjusted price panel):
- gap_{i,t} = hfq_open_{i,t} / hfq_close_{i,t-1} - 1   (overnight gap, causal: uses only t and t-1)
- Primary signal S_{i,t} = gap_{i,t} (raw overnight gap, no cross-sectional transform beyond
  the evaluator's rank IC). Sign = +1.

## Universe and timing
- Dynamic CSI 500: in_csi500 == 1 AND tradable == 1, current active cross-section only.
- Dates: 2010-01-01 to 2025-12-31 (IC sample); early 2010-16, mid 2017-21, late 2022-25.
- Forward target (evaluator only): adjusted open at t+6 / adjusted open at t+1 - 1 on
  tradable endpoints. Signal uses no future information.

## Common mask and missingness (identical for main and challenge)
- Both variants apply the identical joint finite mask BEFORE any cross-sectional operation:
  active (in_csi500==1 & tradable==1) AND finite primary signal AND finite ret5
  (ret5 = hfq_close/hfq_close.shift(5)-1, pct_change(fill_method=None) style, min 5 obs).
- Minimum 30 names per date; dates with fewer are dropped (NaN).
- No control availability filters besides ret5. Evaluator handles other controls.
- Inputs cast to float64. Causal, vectorized pandas/numpy only; no rolling apply.

## Matched experiment (main vs challenge)
- main: returns the original signed primary S (gap) on the common mask. ret5 availability
  is used only for the mask, its effect is NOT removed in main.
- challenge: one-variable cross-sectional OLS residualization of the primary factor
  against ret5 with intercept, on the same dates and same common mask:
  S_{i,t} = a_t + b_t * ret5_{i,t} + e_{i,t}; challenge returns e_{i,t}.
  (ret5 = 5-session close-to-close return, the specified nuisance.)
- Both variants share dates, mask, history and missingness.

## Selection policy
- Precommitted target: main (primary) is always selected. Challenge is the matched
  residualization diagnostic only.
- No post hoc sign changes, no alternate picks, no unstated gates.

## Exact joint rule (fixed)
Primary five-day mean Rank IC >= 0.01 AND NW t(10) >= 2, all three period IC positive,
both partial_ic and full_ic positive with respective t >= 2, annual excess at both 1x and
2x strictly positive, AND the task-specific condition: challenge mean_ic positive AND
challenge nw_t10 >= 2. Any failed gate rejects the JOINT proposition. A rigorous negative
is valid; a missed hurdle is not a statistical rejection of a population null.
