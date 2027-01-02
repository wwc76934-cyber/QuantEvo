# Pre-registration (sealed)

## Question
In dynamic CSI500, does the share of downside volatility in total volatility have cross-sectional predictive, incremental, robust and trading value?

## Economic hypothesis and sign
Downside volatility share (semi-deviation of negative daily returns relative to total volatility) measures the asymmetry of downside risk. Stocks whose recent return distribution is dominated by downside moves should be shunned by risk-averse investors and carry higher expected returns (downside-risk premium). Hypothesis: the factor is POSITIVELY related to forward returns. Falsifiable: if the joint rule below fails, the proposition is rejected.

## Formula
Daily log return r_t = log(close_t / close_{t-1}). Over a 20-session window (min 15 valid):
- downside semi-deviation: sqrt( mean( min(r,0)^2 ) ) over the window (negative part only)
- total volatility: std(r) over the window (ddof=1)
- factor = downside semi-deviation / total volatility (ratio in [0, ~1]); if total vol == 0 -> NaN.
Window choice: 20 sessions is a standard one-month risk window, long enough to estimate a second moment, short enough to be tradeable. Alternative windows (10, 60) are not tested to avoid data mining; the precommitted window is 20.

## Universe and timing
Dynamic CSI500: in_csi500 == 1 AND tradable == 1, current active cross-section only. Signal computed from data up to and including date t (close_t). Forward target (evaluator): adjusted open t+6 / adjusted open t+1 - 1 on tradable endpoints.

## Mask and missingness (identical for main and challenge)
Common mask: in_csi500==1 & tradable==1 & finite primary & finite ret5 (ret5 = hfq_close/hfq_close.shift(5)-1), and at least 30 names per date. Both variants apply this identical joint finite mask before any cross-sectional operation. No control availability filters besides ret5. Inputs cast to float64. pct_change(fill_method=None).

## Variants
- main: original signed primary factor (downside share), no removal of ret5 effect.
- challenge: cross-sectional OLS of primary on intercept + ret5 on the common mask, same dates and mask; returns residuals only. One-variable residualization; removes linear exposure, not rank dependence.

## Matched experiment
Same dates, same mask, same history for main and challenge. Evaluator computes Rank IC vs forward return, NW t(10), period ICs (2010-16, 2017-21, 2022-25), partial (size, industry, beta) and full (size, industry, low_turn60, vol10, ret5) residual ICs, and BT TS-CSNet V2 2017-25 biweekly Top50 at 0x/1x/2x costs.

## Selection policy
Precommitted single formula and window; no alternate picks, no sign changes. Select main (exp1) regardless of outcome.

## Joint rule (all must hold)
1. Primary five-day mean Rank IC >= 0.01
2. Primary NW t(10) >= 2
3. All three period ICs positive
4. partial_ic positive with t >= 2
5. full_ic positive with t >= 2
6. Annual excess strictly positive at both 1x and 2x costs
7. Challenge mean_ic positive AND NW t(10) >= 2
Any failure rejects the joint proposition. No unstated gates.
