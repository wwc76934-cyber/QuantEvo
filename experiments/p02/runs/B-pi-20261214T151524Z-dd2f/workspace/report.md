# Research Report: Short-term Price Reversal in CSI 500

## Research Question
Does short-term price reversal (past 1 to 4 weeks of return) predict the next 5 trading days of return in the CSI 500 universe?

## Data Used
- Source: CSI 500 snapshot (qe-csi500-v1)
- Period: 2015-01-05 to 2023-12-29 (full data from 2014-06-03 but evaluation starts 2015-01-05)
- Fields: hfq_close (back-adjusted prices), float_mv (market cap for neutralization), in_csi500 (universe membership)
- Universe: Stocks with in_csi500 == 1 (observed weekly membership)

## Methodology
1. Define reversal factors as negative past returns over 5, 10, 15, 20 trading days
2. Evaluate predictive power for 5-day forward returns using IC and Rank IC metrics
3. Apply Newey-West correction for autocorrelation in overlapping returns
4. Test robustness: winsorization, different time periods, prediction horizons
5. Neutralize factor against log market cap to remove size bias

## Experiments and Results

### 1. Initial Exploration
- Data covers 2014-06-03 to 2023-12-29 with 2335 trading days
- Average 467 stocks per day in CSI 500 universe, 96% tradable
- Good data coverage with minimal missing values

### 2. Basic Reversal Tests
Tested lookback periods of 5, 10, 15, 20 days (approx 1-4 weeks):
- **5-day lookback**: Rank IC = 0.0250 (t=4.73 NW), L/S return = 0.0018 (t=2.33)
- **10-day lookback**: Rank IC = 0.0319 (t=5.37 NW), L/S return = 0.0020 (t=2.13)
- **15-day lookback**: Rank IC = 0.0363 (t=5.91 NW), L/S return = 0.0022 (t=2.35)
- **20-day lookback**: Rank IC = 0.0388 (t=6.06 NW), L/S return = 0.0026 (t=2.62)

**Finding**: Longer lookback periods produce stronger signals, with 20-day being optimal for 5-day prediction.

### 3. Robustness Tests
- **Winsorization** (5%/95%): No material change (IC=0.0389 vs 0.0388)
- **Time periods**: Signal strongest in 2015-2017 (IC=0.066, t=6.0), weaker but positive in 2018-2020 (IC=0.032, t=3.0), borderline in 2021-2023 (IC=0.019, t=1.7)
- **Prediction horizons**: Signal persists and strengthens for longer horizons (1d: IC=0.029, 10d: IC=0.041, 20d: IC=0.045)
- **Optimal lookback**: Increases with prediction horizon (5d for 1d prediction, 20d for 5d, 40d for 10d)

### 4. Size Neutrality
- Reversal factor has -0.16 correlation with log market cap (past losers tend to be smaller stocks)
- After size neutralization: correlation ~0, Rank IC = 0.0379 (t=6.37 NW), L/S return = 0.0023 (t=2.57)
- Neutralization slightly improves t-statistics

### 5. Final Factor Performance
- **Rank IC**: 0.0379 (Newey-West t=6.37, highly significant)
- **Long-short return**: 0.0023 per 5 days (t=2.57)
- **Annual ICIR**: 1.73
- **Consistency**: Positive in 8 of 9 years, positive daily IC in 57-71% of days depending on year
- **Turnover**: 18.5% for top quantile (moderate)

## Conclusion
**The hypothesis is supported.** Short-term price reversal (specifically 20-day lookback) significantly predicts next 5-day returns in the CSI 500 universe. The effect:
1. Is statistically significant (t=6.37 NW)
2. Persists across most time periods, though strongest in 2015-2017
3. Strengthens with longer prediction horizons
4. Has negative correlation with size, but remains strong after neutralization
5. Produces economically meaningful long-short returns (0.23% per 5 days)

## Limits and Caveats
1. **Time period dependence**: Signal weaker in recent years (2021-2023)
2. **Overlapping returns**: Used Newey-West correction but overlapping structure remains
3. **Data limitations**: No sector classification for further neutralization
4. **Implementation**: Weekly membership snapshots, not daily exact membership
5. **Trial count**: 15 different factor variants tested (multiple lookbacks, neutralizations, etc.)

## Final Factor Definition
20-day price reversal, size-neutralized: `-past_20d_return` residual after regressing on log(market cap).