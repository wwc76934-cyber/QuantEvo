# CSI 500 Snapshot Audit Report

## Executive Summary
This report audits the A-share CSI 500 snapshot dataset mounted at `/data` for quantitative factor research. The dataset contains daily price-volume data for CSI 500 constituents from approximately 2015-2023. Several critical issues were identified that could significantly bias factor studies or backtests, particularly for price-volume based factors.

## Dataset Overview
- **Time period**: Calendar shows 2190 trading days from 2015-01-05 to 2023-12-29
- **Instruments**: 1256 unique instruments in panel data, 1408 universe entries
- **Data files**: 
  - `calendar.parquet`: Trading dates
  - `index.parquet`: CSI 500 index prices
  - `panel.parquet`: Individual stock price-volume data (1.5M rows, 24 cols)
  - `universe.parquet`: Constituent membership periods

## Critical Issues Identified

### 1. Extreme Return Anomaly
**Evidence**: One instrument (SH601155) shows a 198.88% return on 2015-12-04, exceeding all normal Chinese market limits (+10%/-10% for normal stocks, +44%/-36% for IPOs).
**Severity**: High - This single outlier can dramatically distort momentum, reversal, or volatility factors.
**Handling**: Filter returns >50% as likely data errors; investigate corporate actions for legitimate extreme moves.

### 2. Time Alignment Problems
**Evidence**: 
- Panel contains 146 extra dates in 2014 (before official calendar starts)
- Calendar date 2018-06-18 missing from panel (but present in index with missing OHLC)
- Index shows missing OHLC values for 2018-06-18
**Severity**: High - Inconsistent time series disrupts all time-dependent calculations.
**Handling**: Use calendar as authoritative date source; align all data to calendar dates; investigate missing date as potential holiday.

### 3. CSI 500 Membership Inconsistency
**Evidence**: 
- 151 dates have CSI 500 count outside expected 450-550 range
- Early 2014 period shows 0 CSI 500 stocks for all dates
- Average CSI 500 count is 467 (below expected ~500)
**Severity**: High - Incorrect universe construction invalidates factor testing on CSI 500.
**Handling**: Cross-validate with official CSI 500 constituent lists; implement robust membership verification.

### 4. Significant Missing Data
**Evidence**:
- `pct_chg`: 28.8% missing (440,313 rows)
- `ps_ttm`: 28.8% missing (440,132 rows)
- `turn`: 3.3% missing (50,301 rows)
- `float_mv`: 3.3% missing (50,318 rows)
**Severity**: Medium-High - Missing returns and fundamentals affect many factor types.
**Handling**: Implement careful imputation strategies; document missing data patterns; consider exclusion for heavily missing variables.

### 5. Valuation Ratio Outliers
**Evidence**:
- `pe_ttm`: 136,522 negative values, 9,680 values > 1000
- `pb_mrq`: 1,828 negative values, 363 values > 100
- `ps_ttm`: 471 negative values, 1,092 values > 100
**Severity**: Medium - Outliers can distort value factor signals.
**Handling**: Winsorize at reasonable percentiles (e.g., 1st/99th); treat negative ratios carefully.

### 6. Universe Construction Issues
**Evidence**:
- 190 instruments have multiple universe entries (repeated inclusion/exclusion)
- 56 instruments in panel but not in universe
- 2 instruments in universe but not in panel
**Severity**: Medium - Affects backtest accuracy and survivorship bias.
**Handling**: Reconstruct universe from reliable sources; verify membership periods.

### 7. Early Data Period (2014)
**Evidence**: Panel contains 146 trading days from 2014-06-03 to 2014-12-31, but calendar starts at 2015-01-05.
**Severity**: Medium - Creates confusion about valid time period.
**Handling**: Either extend calendar to include 2014 or exclude 2014 data for consistency.

## Impact on Price-Volume Factor Research

### Most Affected Factors:
1. **Momentum/Reversal**: Extreme returns and missing pct_chg values directly impact calculations
2. **Liquidity**: Missing turnover data affects volume-based factors
3. **Volatility**: Time alignment issues disrupt volatility estimation
4. **Value**: Valuation ratio outliers distort P/E, P/B, P/S factors
5. **Size**: Missing float_mv affects market cap calculations

### Less Affected Factors:
- Simple price-based factors (if using adjusted prices)
- Technical indicators (if data cleaning applied)

## Recommended Data Cleaning Pipeline

1. **Date Alignment**: Filter to calendar dates only
2. **Extreme Value Filtering**: Remove returns >50%, winsorize valuation ratios
3. **Missing Data Handling**: 
   - For returns: use price-based calculation when pct_chg missing
   - For fundamentals: consider industry median imputation or exclusion
4. **Universe Construction**: Use verified CSI 500 membership lists
5. **Suspension Filtering**: Use tradestatus flag to exclude suspended stocks
6. **ST Stock Handling**: Filter or adjust for ST stocks using is_st flag

## Conclusion
The dataset requires substantial cleaning before reliable factor research can be conducted. The most critical issues are the extreme return anomaly, time alignment problems, and CSI 500 membership inconsistencies. Researchers should implement a robust preprocessing pipeline addressing all identified issues to avoid biased results.

**Recommendation**: Do not use this dataset for factor research without implementing the cleaning steps outlined above.