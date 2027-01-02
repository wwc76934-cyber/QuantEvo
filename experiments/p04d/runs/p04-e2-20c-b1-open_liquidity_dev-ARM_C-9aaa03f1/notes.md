# Pre-registered hypothesis (written BEFORE any evaluation)

## Factor: Liquidity Instability (LIQ-INST)
Daily measure of instability in trading liquidity:
- liq_t = turnover = volume / tradable (fraction of float traded each day).
- Raw instability: rolling 20d standard deviation of daily changes in log(turnover)
  (i.e., volatility of day-over-day liquidity shocks), scaled by the rolling mean
  level of log-turnover so the signal is comparable across liquid/illiquid names.
- Incremental component: each day, cross-sectionally regress the raw instability on
  (a) 20d return volatility (basic volatility) and (b) past 5d return (basic
  reversal), using CSI500 members; factor = residual. This isolates liquidity
  instability NOT explained by price volatility or reversal.

## Hypothesis
Stocks whose trading liquidity is erratic/unpredictable (beyond what price
volatility or recent reversal explains) are harder to trade, carry higher
execution/liquidity risk, and often reflect unstable speculative flow. Investors
require compensation, so these stocks should underperform.

## Expected sign
Direction = -1 (assigned). Higher factor (more liquidity instability) =>
LOWER 5-day forward returns => negative daily RankIC.

## Falsifier
If the daily RankIC mean over >=100 days is >= +0.01 in magnitude with p <= 0.05
but POSITIVE sign (i.e., instability predicts HIGHER returns), the hypothesis is
falsified -> verdict "opposes". If |mean| < 0.01 or p > 0.05, verdict is
"insufficient" (a precise null is absence of support, not opposition).
No post-hoc sign flips.

## Evaluation plan
1. Sanity-check compute() axes/NaN handling (no evaluate.py run).
2. Run /evaluate.py (trial 1).
3. Stability: year-by-year IC (2022 vs 2023), regime split by market
   volatility (high/low VIX-like proxy = cross-sectional mean |return|),
   extreme-decile spread check vs economic narrative.
4. If dead on arrival, one pre-logged variant (logged BEFORE trial 2):
   Variant B = 20d std of log Amihud price impact (|ret1|/amount), i.e. level
   instability of price impact per yuan traded, residualized vs vol20 & rev5
   the same way, winsorized 3 MAD. Same hypothesis/direction/falsifier.
   Narrative: erratic price impact = unpredictable execution costs.

## Trial log (filled in as runs happen)
- Trial 1 (residualized turnover-shock vol): days=468, mean=+0.0027, t10=+0.32,
  p=0.748 -> precise null, insufficient. Regime split sign-unstable
  (high-vol -0.007 / low-vol +0.014). Baseline corrs small (vol10 .06,
  ret5 .01, amount12 -.03): residualization worked.
