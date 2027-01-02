# Pre-registration (sealed)

## Economic hypothesis
A long upper shadow (upper wick) on a daily bar means intraday buying was pushed back before the close: sellers absorbed the rally. In a liquid mid-cap universe (dynamic CSI500) this is a short-horizon supply/overhang signal: stocks with a large recent upper shadow relative to their daily range should underperform over the next five sessions. Sign: NEGATIVE (short upper-shadow stocks / underweight high upper-shadow stocks).

## Formula (primary, causal, close of day t)
For each security and day t, using adjusted high/low/close (hfq_high, hfq_low, hfq_close):
- upper shadow fraction: us_t = (high_t - max(open_t, close_t)) / (high_t - low_t), with denominator guarded (if high==low -> 0).
- primary = - mean over the last 5 sessions (t-4..t) of us_s.
  (Negative so that a higher factor value = smaller upper shadow = expected outperformance.)
No forward information; all inputs at or before t.

## Universe and mask
- Current active cross-section: in_csi500 == 1 AND tradable == 1 on day t.
- Primary finite (hfq_high/low/close/open finite over the 5-day window), ret5 finite (adjusted close / close.shift(5) - 1), minimum 30 names per date.
- Both variants (main and challenge) apply the IDENTICAL joint finite mask (active & tradable & finite primary & finite ret5) before any cross-sectional operation. No other control availability filters; evaluator handles other controls.
- Missingness: any NaN in the 5-day window makes the primary NaN for that date; no filling.

## Matched experiment
- main: primary signed factor as is (ret5 effect NOT removed).
- challenge: same primary computation on the same dates and mask, then cross-sectional OLS with intercept of primary on ret5; return residuals. One-variable residualization only.
- Same dates, same mask, same history, same missingness for both.

## Windows
- IC 2010-2025; early 2010-16, mid 2017-21, late 2022-25.
- BT: TS-CSNet V2 2017-25 biweekly Top50, 1x and 2x cost, stress 0x/1x/2x.

## Selection policy
- Only two roles: main, challenge. Always select main. No post hoc sign changes or alternate picks.

## Fixed joint rule (all must hold)
1. primary five-day mean Rank IC >= 0.01
2. primary NW t(10) >= 2
3. all three period IC positive
4. partial_ic positive with t >= 2 (size, industry, beta)
5. full_ic positive with t >= 2 (size, industry, low_turn60, vol10, ret5; no beta)
6. annual excess strictly positive at both 1x and 2x
7. challenge mean_ic positive AND nw_t10 >= 2
Any failed gate rejects the JOINT proposition. No extra gates.
