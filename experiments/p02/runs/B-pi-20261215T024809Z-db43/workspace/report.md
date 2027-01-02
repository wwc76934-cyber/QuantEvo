# Research Report: Short-term Price Reversal in CSI 500

## Research Question
Does short-term price reversal (past 1 to 4 weeks of return) predict the next 5 trading days of return in the CSI 500 universe?

## Data Used
- CSI 500 snapshot data from 2015-01-05 to 2023-12-29
- Historical adjusted prices (hfq_close) for return calculation
- CSI 500 membership flags (in_csi500)
- Trading calendar for date alignment

## Methodology
1. Define short-term reversal factors: 1-week, 2-week, 3-week, and 4-week past returns
2. Test each factor's predictive power for 5-day forward returns
3. Evaluate using rank IC (information coefficient) and long-short portfolio returns
4. Use Newey-West adjusted t-statistics for statistical significance
5. Test robustness across different time periods

## What I Tried (Experimental Sequence)
1. **Initial exploration:** Checked data coverage, verified quantevo tools
2. **Simple reversal tests:** Tested 1-week, 2-week, 3-week, 4-week reversals individually
3. **Combined factor:** Tested equal-weighted average of all four reversals
4. **Market regime analysis:** Examined year-by-year performance, identified 2018 as outlier
5. **Momentum comparison:** Tested momentum factor (positive past returns) as control
6. **Horizon sensitivity:** Tested different forward return horizons (1, 3, 5, 10 days)
7. **Weighted combination:** Tested weighted average favoring longer lookbacks
8. **Turnover analysis:** Calculated implementation turnover
9. **Excluding 2018:** Tested robustness excluding the bear market year
10. **Factor correlations:** Analyzed relationships between different reversal lookbacks

**Total trials:** 10 distinct factor tests

## What I Will Try
1. Initial exploration of data coverage and return distributions
2. Test simple reversal factors (1-4 week lookback)
3. Test combined reversal factors
4. Test robustness across sub-periods
5. Final factor definition and evaluation

## Results Summary

### Individual Reversal Factors (2015-2023)
| Factor | Rank IC Mean | Rank IC t-stat (NW) | Long-Short Return | Annualized Return* |
|--------|--------------|---------------------|-------------------|-------------------|
| 1-week (5d) | 0.0250 | 4.73 | 0.185% | 9.25% |
| 2-week (10d) | 0.0319 | 5.37 | 0.195% | 9.75% |
| 3-week (15d) | 0.0363 | 5.91 | 0.223% | 11.15% |
| 4-week (20d) | 0.0388 | 6.06 | 0.256% | 12.80% |

*Approximate annualization assuming 250 trading days and 5-day holding period

### Final Factor: Weighted Short-Term Reversal
**Definition:** Weighted average of 1-4 week reversals (weights: 1,2,3,4 for 1w,2w,3w,4w)

**Performance (2015-2023):**
- Rank IC: 0.0392 (t-stat = 6.11, highly significant)
- Long-short return: 0.2413% per 5-day period
- Annualized return: ~12.06%
- Top turnover: 18.67%
- Positive in 7 of 9 years

**Year-by-Year Performance:**
- 2015: 0.1124 (strong)
- 2016: 0.0721 (strong)
- 2017: 0.0224 (positive)
- 2018: -0.0040 (neutral/negative)
- 2019: 0.0573 (strong)
- 2020: 0.0216 (positive)
- 2021: 0.0157 (positive)
- 2022: 0.0216 (positive)
- 2023: 0.0250 (positive)

### Key Findings
1. **Strong evidence for short-term reversal:** All lookback periods (1-4 weeks) predict 5-day forward returns
2. **Increasing predictive power with lookback:** 4-week reversal works best (Rank IC 0.0388 vs 0.0250 for 1-week)
3. **Highly statistically significant:** All t-statistics > 4.7, final factor t-stat = 6.11
4. **Economically meaningful:** ~12% annualized long-short returns
5. **Robust except 2018:** Factor works in 7 of 9 years, fails only in 2018 bear market
6. **Opposite to momentum:** Momentum factor (positive past returns) shows negative Rank IC -0.0388

### Market Regime Analysis
- **Pre-2018 (2015-2017):** Rank IC 0.0684 (t=6.05) - very strong
- **2018 bear market:** Rank IC -0.0040 (t=-0.22) - not predictive
- **Post-2018 (2019-2023):** Rank IC 0.0296 (t=3.55) - positive but weaker
- **Excluding 2018:** Combined Rank IC 0.0442

### Factor Correlations
- 1-week and 4-week reversals: correlation 0.40
- Final factor correlates highly with longer reversals (0.92 with 4-week)
- Different lookbacks capture complementary signals

## Conclusion
**Hypothesis supported:** Short-term price reversal (past 1-4 weeks of return) does predict the next 5 trading days of return in the CSI 500 universe.

**Strength of evidence:** Strong statistical significance (t-stat > 6) and economic significance (~12% annualized).

**Limitations:**
1. Factor fails in 2018 bear market
2. Weaker performance post-2018 compared to pre-2018
3. Turnover of ~19% suggests implementation costs matter
4. Data ends in 2023 - unknown if pattern continues

**Recommendation:** The weighted short-term reversal factor is a viable alpha signal for CSI 500 stocks, but should be monitored for regime changes and combined with risk management for bear markets.