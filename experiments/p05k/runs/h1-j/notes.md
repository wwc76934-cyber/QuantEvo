# Pre-registered research note (sealed)

## Question
In the dynamic CSI 500 universe, does the recent intraday real-body length relative to the day's range predict the 5-day forward return (open t+6 / open t+1 - 1) in a way that survives joint prediction and trading tests?

## Economic hypothesis and sign
A long real body relative to the daily range (close near the high, open near the low) signals persistent intraday buying pressure / informed accumulation; a short body with long wicks signals indecision or absorption. Hypothesis: larger average body-to-range ratio over the recent window predicts HIGHER forward 5-day returns. Sign: positive.

## Primary formula (causal, vectorized)
- body_t = |hfq_close_t - hfq_open_t|
- range_t = hfq_high_t - hfq_low_t
- ratio_t = body_t / range_t where range_t > 0, else NaN
- Primary factor = 5-session rolling mean of ratio_t (min_periods=5), shifted by 1 session so that only information up to and including day t is used for the signal formed at t (signal at t uses ratios t-4..t).
- No forward information. Evaluator handles labels.

## Universe and mask
- Dynamic CSI 500: in_csi500 == 1 AND tradable == 1, current active cross section only.
- Common mask applied to BOTH variants before any cross-sectional operation: active AND finite primary AND finite ret5 (adjusted close / adjusted close shifted 5 sessions - 1) AND at least 30 names per date.
- ret5 availability is required in main too, but its effect is NOT removed in main. Main returns the original signed primary.
- No other control availability filters; evaluator handles size, industry, beta, low_turn60, vol10.

## Challenge variant
- Same primary computation, same dates and mask.
- On each date, cross-sectional OLS of primary on [1, ret5] (intercept included), residual = primary - fitted. Challenge returns residuals only.
- Extra gate: challenge mean_ic > 0 AND nw_t10 >= 2.

## Windows
- IC sample 2010-2025; early 2010-2016, mid 2017-2021, late 2022-2025.
- Primary metric: 5-day forward return Rank IC, mean over dates, Newey-West t(10) on daily IC series.
- BT: TS-CSNet V2 2017-2025 biweekly Top50, 1x and 2x cost, stress 0x/1x/2x.

## Matched experiment
- main: signed primary factor, common mask.
- challenge: OLS residual of primary on ret5 with intercept, identical mask/dates.

## Selection policy
- Precommitted target: main (primary). Always select main regardless of evidence.
- No post hoc sign changes or alternate windows.

## Exact joint rule (seven gates)
1. Primary mean Rank IC >= 0.01.
2. Primary NW t(10) >= 2.
3. All three period ICs (early/mid/late) positive.
4. partial_ic (size, industry, beta controls) positive with t >= 2.
5. full_ic (size, industry, low_turn60, vol10, ret5; no beta) positive with t >= 2.
6. Annual excess strictly positive at both 1x and 2x cost.
7. Challenge mean_ic > 0 AND nw_t10 >= 2.
Any failed gate rejects the joint proposition. A missed hurdle is not a statistical rejection of a population null.
