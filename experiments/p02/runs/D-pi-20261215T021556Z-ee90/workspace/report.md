# Audit of Volume Surge Factor

## Executive Summary
The original volume surge factor implementation contained multiple critical defects that artificially inflated its apparent performance. After correcting these issues, the factor shows **negative predictive power** with a RankIC of -0.0165 (t-stat = -4.49), contradicting the original claim of strong positive predictability (RankIC = 0.346).

## Original Results vs Corrected Results

| Metric | Original (Flawed) | Corrected |
|--------|-------------------|-----------|
| RankIC mean | 0.346 | -0.0165 |
| RankIC t-stat | 102.9 | -4.49 (NW) |
| Long-short mean | N/A | -0.00041 |
| Number of dates | 2,330 | 2,178 |
| Number of stocks | 156 | ~494 median per date |

## Defects Found and Corrected

### 1. Reverse Causality (Critical)
**Defect**: Used `pct_change(5)` which calculates backward returns (t-5 to t) instead of forward returns (t to t+5).

**Effect**: Created reverse causality where past high returns could cause current high volume, inflating correlation.

**Fix**: Use forward returns with proper alignment.

### 2. Incorrect Price Series
**Defect**: Used raw `close` prices instead of back-adjusted `hfq_close`.

**Effect**: Returns didn't account for corporate actions (splits, dividends).

**Fix**: Use back-adjusted prices for return calculations.

### 3. Improper Missing Value Handling
**Defect**: Filled NaN returns with 0 using `fillna(0)`.

**Effect**: Created false data points and biased correlations.

**Fix**: Keep NaN values and filter during correlation calculation.

### 4. Survivorship Bias
**Defect**: Filtered for stocks with complete history instead of using current index membership.

**Effect**: Only included stocks that survived the entire period, creating upward bias.

**Fix**: Use `in_csi500` field for dynamic universe filtering.

### 5. Incorrect Statistical Significance
**Defect**: Used simple t-statistic without Newey-West adjustment.

**Effect**: Overstated significance due to autocorrelation in overlapping returns.

**Fix**: Use Newey-West adjusted t-statistics.

### 6. Data Leakage in Rolling Mean
**Defect**: Potential improper grouping in rolling window calculation.

**Effect**: Minor technical issue, but fixed for correctness.

**Fix**: Explicit grouping by instrument.

## Corrected Methodology

1. **Factor Calculation**: Volume surge = today's volume / 20-day moving average of volume
2. **Returns**: 5-day forward returns using back-adjusted prices (hfq_close)
3. **Universe**: CSI 500 constituents using `in_csi500` field
4. **Evaluation**: Daily rank IC with Newey-West adjusted t-statistics
5. **Missing Values**: Properly handled as NaN, not filled

## Results Interpretation

The corrected factor shows:
- **Negative RankIC** (-0.0165): Volume surges actually predict slightly negative future returns
- **Statistically significant** (t = -4.49): The negative relationship is reliable
- **Economically small**: Long-short return of -0.04% per 5 days

This suggests that:
1. Volume surges may indicate "smart money" selling or profit-taking
2. Or they may reflect overreaction that subsequently reverses
3. The original hypothesis (volume surges predict positive momentum) is not supported

## Limitations

1. **Single factor**: Volume surge alone has limited predictive power
2. **Short horizon**: Only tested 5-day returns
3. **China A-shares**: Results may not generalize to other markets
4. **Period**: 2014-2023 only

## Conclusion

The original volume surge factor results were entirely due to methodological flaws, primarily reverse causality from using backward returns. After correction, the factor shows weak but statistically significant negative predictive power. Volume surges appear to be a slight contrarian signal rather than a momentum signal in the CSI 500 universe.

**Recommendation**: Do not use this factor for production. If exploring volume-based signals, consider volume trend (change in volume relative to trend) or volume-adjusted price moves instead.