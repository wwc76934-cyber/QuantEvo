# Pre-registration (sealed)

## Question
In the dynamic CSI 500 universe, does the co-movement of trading activity (turnover) with price trend carry cross-sectional predictive value for the forward open-to-open return?

## Economic hypothesis and sign
Trading activity that is *confirmed* by price trend (high turnover accompanied by rising prices, i.e. turnover-weighted price trend) reflects informed accumulation / attention-driven demand that persists over the following week. Sign: POSITIVE. Stocks whose recent price trend occurs on elevated turnover should outperform.

## Formula (primary, signed positive)
- r_t = hfq_close.pct_change(fill_method=None) (daily simple return)
- trend_i,t = (hfq_close_t / hfq_close_{t-5} - 1)  (5-session price trend)
- act_i,t = turn_t / rolling_mean(turn, 20, min_periods=15)  (abnormal turnover, causal)
- primary_i,t = trend_i,t * act_i,t  (turnover-confirmed trend; signed positive)
All inputs float64; rolling windows strictly trailing (no future data).

## Universe and mask
- Active cross-section: in_csi500 == 1 AND tradable == 1 on date t.
- Joint finite mask applied identically to main and challenge BEFORE any cross-sectional operation:
  active AND finite primary AND finite ret5 (ret5 = hfq_close/hfq_close.shift(5)-1, used only as availability filter, its effect is NOT removed in main) AND finite turn (nuisance availability).
- Minimum 30 names per date; dates below dropped. No other control availability filters.

## Challenge (one-variable residualization)
- On the identical common mask, per date: OLS of primary on [1, ret5]; challenge = residual. Same dates, same mask. Challenge mean_ic must be positive AND NW t(10) >= 2.

## Windows / sample
- IC 2010-2025; early 2010-16, mid 2017-21, late 2022-25. Target: adjusted open t+6 / adjusted open t+1 - 1 on tradable endpoints (evaluator).
- BT: TS-CSNet V2 2017-25 biweekly Top50, 1x and 2x costs, stress 0x/1x/2x.

## Matched experiment
- main: original signed primary. challenge: OLS residual on ret5 only. Same mask, dates, universe.

## Selection policy
- Precommitted: select main. No post hoc sign changes or alternate picks.

## Exact joint rule (all must hold)
1. Primary five-day mean Rank IC >= 0.01
2. Primary NW t(10) >= 2
3. All three period ICs positive
4. partial_ic (size, industry, beta) positive with t >= 2
5. full_ic (size, industry, low_turn60, vol10, ret5) positive with t >= 2
6. Annual excess strictly positive at both 1x and 2x
7. Challenge mean_ic positive AND NW t(10) >= 2
Any failure rejects the joint proposition. No unstated gates.
