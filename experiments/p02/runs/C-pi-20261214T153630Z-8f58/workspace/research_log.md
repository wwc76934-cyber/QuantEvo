# Research Log

## 2025-03-28 Initial Exploration
- Loading data and understanding structure
- Data covers 2015-01-05 to 2023-12-29
- Need to test price-volume factors for 5-day forward returns
- First step: examine basic data statistics and test simple momentum factor

## 2025-03-28 Round 1: Simple Momentum Factors
- Test 1-day, 5-day, and 20-day momentum using past returns
- Evaluate with qe.evaluate() to get IC and RankIC statistics
- Use Newey-West adjusted t-statistics for overlapping returns

**Results:**
- All momentum factors show negative IC (short-term reversal)
- 20-day momentum has strongest effect: Rank IC = -0.0388, t = -6.06
- 1-day momentum: Rank IC = -0.0130, t = -4.06
- 5-day momentum: Rank IC = -0.0250, t = -4.73
- Volume-weighted 5-day momentum: Rank IC = -0.0258, t = -4.96
- All factors statistically significant (|t| > 2)
- Short-term reversal appears to be present in CSI 500 over 5-day horizon

**Next:** Test volume-based factors and price-volume interactions

## 2025-03-28 Round 2: Volume-Based Factors
- Test abnormal volume, volume-price trend, money flow index, VWAP deviation, abnormal turnover, dollar volume growth

**Results:**
- All volume factors also show negative IC
- Volume-Price Trend has strongest effect: Rank IC = -0.0443, t = -8.36
- VWAP deviation: Rank IC = -0.0303, t = -4.94
- Abnormal volume: Rank IC = -0.0166, t = -4.52
- Money flow index: Rank IC = -0.0179, t = -3.61
- All factors statistically significant (|t| > 2)
- Consistent with short-term reversal: high volume accompanying price moves predicts reversal

**Next:** Test combinations and interactions between price and volume signals

## 2025-03-28 Round 3: Price-Volume Combinations
- Test various interactions between price changes and volume

**Results:**
- Found TWO POSITIVE factors:
  1. Reversal volume confirmation (-price_change * abnormal_vol): Rank IC = 0.0258, t = 4.96
  2. Mean reversion volume filter (-price_change / abnormal_vol): Rank IC = 0.0214, t = 4.26
- Negative factors continue reversal pattern
- Financial rationale: Stocks that drop on high volume may be oversold and bounce back
- Stocks that drop on normal/average volume may also mean-revert

**Next:** Refine the best positive factor and test robustness

## 2025-03-28 Round 4: Factor Refinement
- Test different parameterizations of reversal volume confirmation
- Test variations: log volume, z-score, signed volume, rank-based

**Results:**
- Best parameters: 20-day price change, 10-day volume average
- Rank IC = 0.0358, t = 5.80
- Positive in 8/9 years, strongest in 2015 and 2019
- **Even better**: Rank-based version (rank(price_change) * rank(volume))
  - Rank IC = 0.0463, t = 7.55 (STRONGEST)
  - Long-short mean = 0.29% per 5-day period
  - More robust to outliers
- Financial rationale: Stocks ranked high on both price drop and high volume tend to bounce back
- Volume provides confirmation that price move was traded, not just stale quotes

**Conclusion:** Rank-based price-volume reversal is the best factor