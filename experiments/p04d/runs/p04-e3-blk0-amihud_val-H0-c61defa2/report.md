# Report: Trailing 15-session Amihud illiquidity vs 5-day forward returns

## Factor definition
- Per instrument and date: daily illiquidity = |hfq_close / hfq_close.shift(1) - 1| / amount.
- amount == 0 is treated as NaN (no imputation).
- Factor = trailing 15-session arithmetic mean of daily illiquidity, computed with
  `rolling(15, min_periods=15)`, so a full 15-session window of non-NaN values is required;
  otherwise the factor is NaN. Gaps are never filled.

## Result (assigned direction: +1)
- Days with valid paired ranks: 463 (>= 100 required)
- Mean daily RankIC: **+0.04874** (|mean| >= 0.01 required)
- Newey-West t (lag 10): **4.097**, two-sided p = 4e-05 (<= 0.05 required)
- Annual mean IC: 2022 = +0.0525, 2023 = +0.0451 (positive and stable in both years)
- Quintile mean 5-day forward returns rise monotonically from Q1 (-0.352%) to Q5 (+0.057%);
  Q5 - Q1 spread = +0.409% per 5 days.

## Verdict: supports
All three pre-registered thresholds (100 days, |mean IC| >= 0.01, p <= 0.05) are met and the
sign of the mean RankIC matches the assigned direction (+1): stocks with higher trailing
Amihud illiquidity tend to earn HIGHER 5-day forward returns in this panel.

## Reasoning
The Amihud ratio scales absolute returns by traded amount, so high values identify names that
move a lot on thin turnover — a classic illiquidity/price-impact proxy. The positive RankIC is
consistent with an illiquidity premium (compensation for bearing liquidity risk) and/or with
short-horizon continuation in illiquid, under-attended CSI500 names. The signal is stable
across both calendar years and across volatility regimes (high-vol days IC +0.047, low-vol days
IC +0.049), and is not explained by simple reversal/momentum or size proxies alone: the
baseline rank correlation with trailing 10-day volatility is -0.19 (so the factor is not just
volatility), with 5-day past return +0.026 and with 12-day amount +0.075.

## Limitations
- Exploratory evidence only: one specification, one panel (CSI500 members, 2022-2023), one
  horizon (5 days). No out-of-sample validation; results must not be read as a performance claim.
- The factor is highly right-skewed (median cell is 0.0 in the reported quantiles because the
  distribution is concentrated near zero); Rank IC is rank-based, but magnitude-based
  portfolio weights could be dominated by extreme illiquidity outliers.
- Illiquidity is correlated with size, volatility, and recent return behavior; the positive IC
  may partly reflect these overlapping styles rather than a pure liquidity premium.
- Microstructure contamination: large |ret|/amount can reflect news or one-off prints, not
  persistent illiquidity.
- Newey-West with lag 10 on daily IC mitigates but may not fully remove autocorrelation from
  the 5-day overlapping horizon.

## Why negative evidence would have been valid
Had the mean IC been negative with |mean| >= 0.01 and p <= 0.05, that would have legitimately
opposed the assigned direction: the same test is two-sided on the statistic and one-sided only
in how we compare its sign to the assigned +1. A significant negative IC would indicate that
illiquid names underperform at this horizon (e.g., liquidity-driven selling pressure or
illiquidity as a risk that fails to be compensated in this sample), and the pre-registered
thresholds would make that a real finding rather than noise. Conversely, an insignificant or
too-short result (days < 100, |mean| < 0.01, or p > 0.05) would be recorded as
"insufficient" — absence of evidence at this horizon/panel, not proof of absence, since power
is limited by 463 overlapping-horizon days and a single market regime pair (2022-2023).
