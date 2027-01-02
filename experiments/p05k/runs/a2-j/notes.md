# Pre-registered research note (sealed)

## Question
In dynamic CSI500, can the day-over-day change in traded share volume (volume) be jointly validated by a five-day-ahead prediction test and a trading test?

## Economic hypothesis
Traded share volume is a noisy proxy for attention/information arrival. A sudden day-over-day surge in volume (relative to its own recent level) reflects new information or disagreement that diffuses over the following week, so stocks with a larger positive volume change should earn higher forward returns over the next five sessions. Sign: positive (long high volume-change, short low).

## Formula (primary)
For each stock i on date t, with volume V (float64, shares):
  rv_t = V_t / V_{t-1} - 1
  signal_{i,t} = mean over k=1..5 of rv_{i,t-k+1}  (i.e. average of the last five daily relative volume changes, including the change at t)
Equivalently signal = (mean of V_t..V_{t-4}) / (mean of V_{t-1}..V_{t-5}) - 1, computed as the mean of the five daily ratios minus one. All inputs are causal (no future data). No forward target is used in the signal or mask.

## Universe and timing
Dynamic CSI500: in_csi500 == 1 AND tradable == 1 on date t (current active cross section only). Signal uses data up to and including t; the evaluator's forward target is adjusted open at t+6 / adjusted open at t+1 - 1 on tradable endpoints.

## Missingness / minimum observations
- Both volume_t and volume_{t-1} must be finite for each of the five daily changes; otherwise the signal is NaN.
- Common joint finite mask applied BEFORE any cross-sectional operation, identical for main and challenge: active (in_csi500==1 & tradable==1), finite primary signal, finite ret5 (adjusted close / adjusted close shifted 5 sessions - 1, pct_change(fill_method=None)), and at least 30 names on the date. Dates failing the 30-name minimum are dropped for both variants.
- ret5 availability is required in the mask for both variants, but its effect is NOT removed in main.

## Variants
- main: returns the original signed primary signal only.
- challenge: on the identical common mask, cross-sectional OLS of the primary signal on [1, ret5] (intercept included), returning residuals. Same dates, same mask, same primary computation.

## Windows / periods
IC sample 2010-2025; early 2010-2016, mid 2017-2021, late 2022-2025. BT: TS-CSNet V2 2017-2025 biweekly Top50, 1x and 2x cost, stress 0x/1x/2x.

## Matched experiment
main vs challenge differ only by the one-variable cross-sectional linear residualization on ret5 with intercept, same dates and mask.

## Selection policy
Precommitted target = main. Always select main regardless of results. No post hoc sign changes or alternate picks.

## Exact joint rule (all must hold, else reject the JOINT proposition)
1. Primary five-day mean Rank IC >= 0.01.
2. Primary NW t(10) >= 2.
3. All three period ICs (early, mid, late) strictly positive.
4. partial_ic (size, industry, beta) positive with NW t >= 2.
5. full_ic (size, industry, low_turn60, vol10, ret5; no beta) positive with NW t >= 2.
6. Annual excess strictly positive at both 1x and 2x cost.
7. Challenge: mean_ic positive AND nw_t10 >= 2.
Any failed gate rejects the joint proposition. No unstated gates.
