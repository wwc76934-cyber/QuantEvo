# Falsification report: liquidity instability residual vs. vol10 + ret5

## Question
Prior P04-b experiments found raw negative RankIC (~-0.025, t~-3.0) for 10d log-amount
volatility and 20d amount CV on the CSI500 panel (higher liquidity instability -> lower
5-day returns). Test whether that effect is *incremental* beyond standard controls
(10d return volatility vol10; 5d reversal ret5), or redundant with them.

## Method (leak-free)
`factor.py` computes, per date using only information available at that date:
- vol10 = std of daily close returns over 10d (min_periods 8); ret5 = close(t)/close(t-5)-1.
- liq_vol = std of log(amount) over 10d; amt_cv = 20d std/mean of amount (min_periods 12);
  combined as the cross-sectional z-score average of the two.
- The combined instability score is residualized **cross-sectionally each day** via OLS on
  [1, vol10, ret5] (only rows where all three are present, >=30 names). The signal is the
  z-scored residual: higher = more instability *not explained by* vol10 and ret5.
- No imputation; NaN preserved for inactive/gapped observations. No future data used.

## Result (signed evaluation receipt, exp-001-5ca780d1, receipt_verified=true)
- days = 467, mean daily RankIC = **+0.00033**, Newey-West t10 = **0.0398**, p = **0.968**.
- Annual mean IC: 2022 = -0.0207, 2023 = +0.0209 (sign flip by year).
- Volatility regimes: high-vol days mean IC = -0.0171, low-vol days = +0.0184 (sign flip).
- Quintile mean 5d returns are flat (Q5-Q1 spread = +0.00015, essentially zero); the
  extreme-decile quadrant check shows the top decile is dominated by
  "price_down_vol_down" names, i.e. after residualization the top-instability decile no
  longer behaves like a distinct short candidate.
- Baseline RankICs on this panel: ret5 = -0.0798 (reversal works), vol10 = -0.0239,
  amount12 = -0.1247.

## Verdict: `insufficient` (falsified as incremental signal)
Per the decision table: days >= 100 but |mean| = 0.00033 < 0.01 and p = 0.968 > 0.05, so
directional evidence is absent. This is a **precise null**, not `opposes`: there is no
statistically significant opposite-sign evidence, only absence of support.

## Interpretation
The residual IC (~0.000) versus the raw prior IC (~-0.025) means the P04-b liquidity-
instability effect is **fully absorbed by vol10 and ret5**. Illiquid, volatile names are
exactly the ones with high return vol and large recent drawdowns; once those controls are
removed, liquidity instability adds no incremental 5-day return information. The residual
signal is also **unstable**: its IC flips sign between 2022 and 2023 and between high- and
low-volatility regimes, so even the small raw effect is not regime-robust.

## Why negative evidence can be valid here
- The evaluation is pre-registered in direction (-1) and the verdict rule was applied
  mechanically without flipping; a well-powered null (467 days, t10 ~ 0.04) is informative:
  it rules out an incremental effect of the prior magnitude (-0.025) with high confidence.
- Residualization is the standard test of incrementality; a signal that dies under OLS
  residualization against two simple controls is redundant by construction of the claim.
- Honest `insufficient` prevents false-positive accumulation: counting the raw signal as
  "supported" would double-count information already captured by vol10/ret5.

## Limitations
- Exploratory evidence only; no performance claims. Single panel (CSI500, 2022-2023).
- OLS residualization is linear; a nonlinear (e.g., interaction or tail-only) incremental
  effect is not excluded by this test.
- min_periods < window (8/10, 12/20) trades slight estimator noise for coverage
  (post-65d tradable coverage 0.9887, nan_rate 0.035); no imputation was applied.
- The 2022/2023 sign flip suggests any residual effect, if it exists, is regime-dependent
  and would need out-of-sample confirmation.
