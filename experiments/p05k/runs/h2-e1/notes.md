# Pre-registration (sealed)

## Economic hypothesis
Within the dynamic CSI 500 universe, the close of a session relative to the midpoint of that session's high-low range measures intraday order-flow pressure: a close near the high indicates late-session buying demand that is not fully reflected in the close-to-close return. We hypothesise that the recent average of this intraday location signal predicts the next five-day return positively (continuation of demand pressure), and that this predictive content survives linear controls for size, industry, beta, turnover, volatility and past five-day return, and is economically implementable.

## Signal (primary, signed)
For each security i and date t:
- loc(i,t) = (close(i,t) - low(i,t)) / (high(i,t) - low(i,t)) - 0.5, using adjusted (hfq) close/high/low; undefined (NaN) when high == low.
- Primary factor F(i,t) = mean of loc(i,t-k) for k = 0..4 (five-session simple average of the daily location offset).
- Sign: positive (higher factor -> higher expected forward return). Direction = +1.

## Universe, timing, mask
- Universe: in_csi500 == 1 AND tradable == 1 on date t (current active cross section only).
- Common finite mask applied identically to main and challenge BEFORE any cross-sectional operation: active AND finite F AND finite ret5 (ret5 = hfq_close / hfq_close.shift(5) - 1, pct_change(fill_method=None) semantics), AND finite high/low/close for the 5-session window (guaranteed by F being finite).
- Minimum 30 valid names per date; dates with fewer are dropped (all-NaN row).
- No other control availability filter. No forward information in signal or mask.
- All inputs cast to float64. Causal, vectorised pandas/numpy only.

## Challenge (one-variable residualisation)
On the identical common mask and dates, for each date cross-sectionally regress F on [1, ret5] by OLS and return the residual. Main returns the original signed F (ret5 mask applied but ret5 effect NOT removed in main).

## Matched experiment
- main: primary factor, full sample 2010-2025 (IC), early 2010-16 / mid 2017-21 / late 2022-25.
- challenge: OLS residual of primary on ret5 with intercept, same dates/mask.
- Controls for partial (size, industry, beta) and full (size, industry, low_turn60, vol10, ret5) IC are computed by the evaluator.
- Backtest: TS-CSNet V2 2017-25 biweekly Top50, 1x and 2x cost, stress 0x/1x/2x.

## Selection policy
No variant search. Single pre-specified formula, sign and windows. If the joint rule fails, the proposition is rejected; no sign flip or alternate pick.

## Exact joint rule (all must hold)
1. Primary five-day mean Rank IC >= 0.01.
2. Primary NW t(10) >= 2.
3. All three period ICs (early, mid, late) positive.
4. partial_ic positive with t >= 2.
5. full_ic positive with t >= 2.
6. Annual excess strictly positive at both 1x and 2x cost.
7. Challenge mean_ic positive AND challenge NW t(10) >= 2.

Any failed gate rejects the joint proposition. Missing a hurdle is not a statistical rejection of a population null.
