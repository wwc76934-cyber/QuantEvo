# Pre-registered research note (sealed)

## Economic hypothesis
Within the dynamic CSI500 universe, the closing price's position inside the day's high-low range carries information about end-of-day order-flow imbalance (buying pressure pushes the close toward the high). A close persistently near the top of its daily range is hypothesised to predict positive forward returns over the next five sessions (target: adjusted open t+6 / adjusted open t+1 - 1). Sign: positive.

## Primary formula (main)
For each stock-day, with adjusted (hfq) prices:
- mid = (hfq_high + hfq_low) / 2
- clv = (hfq_close - mid) / ((hfq_high - hfq_low) / 2)   (range-normalised close location, in [-1, 1]; set to NaN when high == low)
- Primary factor = 5-session rolling mean of clv (min_periods = 5), i.e. average close-location over the past five sessions, computed causally (no future data).
Direction: higher (close nearer the high) -> higher expected forward return.

## Universe and timing
- Dynamic CSI500: in_csi500 == 1 AND tradable == 1, current active cross-section only.
- Signal at date t uses only data up to and including t. Forward label handled by evaluator (open t+1 to open t+6).
- Inputs cast to float64.

## Common mask (identical for main and challenge)
Before any cross-sectional operation, both variants require: in_csi500 == 1, tradable == 1, finite primary factor, finite ret5 (adjusted close / adjusted close shifted 5 sessions - 1, pct_change(fill_method=None)), and at least 30 valid names on the date. No other control-availability filters. ret5 availability is required in main too, but main does NOT remove ret5's effect.

## Challenge (one-variable residualisation)
Same primary computation on the same mask; then per date, cross-sectional OLS of primary on [1, ret5] with intercept; challenge returns the residuals. Same dates, same mask.

## Windows
IC 2010-2025; early 2010-2016, mid 2017-2021, late 2022-2025. BT: TS-CSNet V2 2017-2025 biweekly Top50, 1x and 2x costs, stress 0x/1x/2x.

## Matched experiment
main = signed primary; challenge = OLS residual of primary on ret5 (with intercept) on the common mask. Both evaluated with identical masks/history/missingness.

## Selection policy
Pre-committed: select main regardless of outcome; no post-hoc sign changes or alternate picks.

## Exact joint rule (all must hold)
1. Primary five-day mean Rank IC >= 0.01
2. Primary NW t(10) >= 2
3. All three period ICs positive (early, mid, late)
4. partial_ic (size, industry, beta controls) positive with t >= 2
5. full_ic (size, industry, low_turn60, vol10, ret5; no beta) positive with t >= 2
6. Annual excess strictly positive at both 1x and 2x costs
7. Challenge mean_ic positive AND NW t(10) >= 2
Any failed gate rejects the joint proposition. No unstated gates.
