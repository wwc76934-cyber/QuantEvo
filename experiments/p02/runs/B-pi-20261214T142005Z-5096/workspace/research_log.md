# Research Log: Short-term Price Reversal in CSI 500

## 2025-04-11 Initial Exploration

**Expected**: The data should have daily prices and returns for CSI 500 stocks from 2015-01-05 to 2023-12-29. Need to understand data coverage and basic statistics.

**What I saw**:
- Data covers 2335 trading days from 2014-06-03 to 2023-12-29
- Universe size averages ~467 stocks, max 500 (CSI 500 index)
- Early dates (2014-06) have 0 members - likely pre-index data
- Forward 5-day returns have mean 0.23%, std 6.71%
- About 1.46M valid forward return observations

## 2025-04-11 First Reversal Test

**Expected**: Short-term reversal (past 1-4 weeks returns) should negatively predict next week's returns (i.e., stocks that went up should go down).

**What I saw**:
- Strong reversal signal! Past 5-day returns negatively predict next 5-day returns (Rank IC = 0.026, t=4.96)
- Effect gets stronger with longer lookback: 20-day reversal has Rank IC = 0.040, t=6.33
- ICIR annual ranges from 1.23 (5-day) to 1.74 (20-day)
- Long-short returns positive and significant
- Momentum (positive sign) shows opposite, negative IC as expected
- Some year variation: strong in 2015-2016, weaker/negative in 2018, 2023

## 2025-04-11 Robustness Tests

**What I saw**:
1. **Log returns**: Similar results, slightly lower but still strong
2. **Skip most recent day**: Weaker but still significant (t=5.81 for 20-day), suggesting some microstructure effects
3. **Linear decay weighting**: Weaker than equal weighting, suggesting older returns still matter
4. **Different horizons**: Strongest IC at 20-day horizon (0.047), but highest ICIR at 1-day horizon (2.78)
5. **Market conditions**: Works in both bull and bear markets, slightly stronger in bull

## 2025-04-11 Volume and Turnover Analysis

**What I saw**:
1. **Volume adjustment**: High-volume weighted reversal shows similar or slightly better performance for short horizons
2. **Turnover**: 18.67% daily turnover for top quintile - relatively low for a weekly strategy
3. **Quantile analysis**: Clear monotonic pattern across quantiles, stronger with more quantiles (10-quantile long-short: 0.38% per 5 days, t=2.96)
4. **Stability**: Strong in early period (2015-2017), weaker but still positive in most recent periods

**What I will do next**:
1. Test combination with other simple factors (size, value)
2. Check for data mining concerns (multiple testing)
3. Create final factor definition
4. Write report and deliverables