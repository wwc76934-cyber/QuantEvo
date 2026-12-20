# Sealed pre-registration (notes.md, written once, never edited)

## Central question
In the dynamic CSI500 universe, does the recent intraday real-body length relative to the same-day high-low range carry cross-sectional predictive information for the next five-day return that survives the joint screening and implementation gates?

## Economic hypothesis and sign
A long real body relative to the day's range (close far from open, small wicks) is read as directional conviction / information-driven trading; a short body with long wicks is read as indecision or liquidity-provision noise. Hypothesis: stocks whose recent average body-to-range ratio is HIGH earn higher forward five-day returns. Direction: POSITIVE (long high ratio, short low ratio).

## Primary formula (main)
For each stock-day with hfq_open, hfq_close, hfq_high, hfq_low finite and high > low:
  body_t = |close_t - open_t| / (high_t - low_t)   in [0,1]
  raw_t  = mean of body over the trailing 5 sessions INCLUDING t (min_periods=5, all 5 finite)
  signal = raw_t - rolling_mean(raw, 60, min_periods=40)  (deviation from own recent norm)
Signal is computed on the full panel first (causal, backward-looking only), then restricted to the active cross section. No forward information is used.

## Universe, timing, mask
- Universe: in_csi500 == 1 AND tradable == 1 on date t (current active cross section only).
- Common joint finite mask applied BEFORE any cross-sectional operation, identical for main and challenge:
  active AND finite primary signal AND finite ret5 (adjusted close / adjusted close shifted 5 sessions - 1, pct_change(fill_method=None) style) AND at least 30 names on the date.
- ret5 availability is used only as a mask in main; its effect is NOT removed in main. Main returns the original signed primary only.
- Challenge: on the same dates and same mask, cross-sectional OLS of the primary signal on [1, ret5] (intercept included), residual returned. Nothing else is residualized.
- No control-availability filters (size, industry, beta, low_turn60, vol10) are applied in the signal; the evaluator handles them.
- All inputs cast to float64; pandas pct_change(fill_method=None); vectorized, no rolling apply.

## Windows
- IC sample 2010-2025; early 2010-2016, mid 2017-2021, late 2022-2025.
- Backtest 2017-2025 biweekly Top50, TS-CSNet V2, 0x/1x/2x costs.

## Matched experiment
main = primary signal; challenge = primary residualized on ret5 with intercept, same dates/mask. Both evaluated with the same evaluator and same forward target (open t+6 / open t+1 - 1).

## Selection policy
Only main and challenge are run. main is always selected. No sign flips, no alternate windows, no alternate formulas after seeing evidence.

## Exact joint rule (all must hold, else reject the joint proposition)
1. Primary five-day mean Rank IC >= 0.01.
2. Primary NW t(10) >= 2.
3. All three period ICs (early, mid, late) positive.
4. partial_ic (size, industry, beta controls) positive with NW t >= 2.
5. full_ic (size, industry, low_turn60, vol10, ret5; no beta) positive with NW t >= 2.
6. Annual excess strictly positive at both 1x and 2x costs.
7. Challenge mean_ic positive AND challenge NW t(10) >= 2.
A missed hurdle rejects the joint proposition; it is not a statistical rejection of a population null.
