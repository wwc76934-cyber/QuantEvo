# CSI 500 Snapshot Audit - Research Log

## Initial Exploration (Start)
- Data files: calendar.parquet, index.parquet, panel.parquet, universe.parquet
- Calendar: 2190 dates from 2015-01-05 to 2023-12-29
- Panel: 1,528,326 rows, 24 columns, 1256 unique instruments
- Universe: 1408 entries with start/end dates for instruments
- Index: CSI 500 index prices with OHLC and total return close

## Initial Observations:
1. Panel data starts earlier (2014-06-03) than calendar (2015-01-05)
2. Universe has 1408 entries but only 1256 unique instruments in panel
3. Index data has 1 missing value in OHLC columns (2189 non-null vs 2190 rows)
4. Need to check for: missing values, coverage gaps, time alignment, abnormal values

## Detailed Findings:

### Missing Values (Completed)
- pct_chg: 28.81% missing (440,313 rows)
- ps_ttm: 28.80% missing (440,132 rows)  
- turn: 3.29% missing (50,301 rows)
- float_mv: 3.29% missing (50,318 rows)
- volume/amount: 0.03% missing (420 rows each)
- pb_mrq: 0.00% missing (25 rows)

### Time Alignment Issues
- Panel has 146 extra dates in 2014 (before official calendar starts)
- Calendar has 1 date missing from panel: 2018-06-18
- Index has missing OHLC data for 2018-06-18 (close price exists)

### Abnormal Values
- 1 extreme return case: SH601155 on 2015-12-04 with 198.88% return
- Valuation ratios have extreme ranges:
  - pe_ttm: -119,702 to 661,439 (136,522 negative values)
  - pb_mrq: -862 to 918 (1,828 negative values)
  - ps_ttm: -1,716 to 1,039 (471 negative values)

### Universe Construction
- 190 instruments have multiple universe entries (repeated inclusion/exclusion)
- 56 instruments in panel but not in universe
- 2 instruments in universe but not in panel
- CSI 500 flag shows 0 stocks for all 2014 dates

### Coverage Gaps
- Average instruments per day: 655
- CSI 500 stocks per day: Average 467, ranges 0-500
- 151 dates have CSI 500 count outside 450-550 range
- Early 2014 period has no CSI 500 flagged stocks

## Audit Completed:

### Key Findings Summary:
1. **Extreme Return**: SH601155 shows 198.88% return on 2015-12-04 - exceeds all market limits, likely data error
2. **Time Alignment**: 146 extra dates in 2014, missing date 2018-06-18 in panel
3. **CSI 500 Membership**: 151 dates outside 450-550 range, average 467 (below expected ~500)
4. **Missing Data**: pct_chg 28.8% missing, ps_ttm 28.8% missing
5. **Valuation Outliers**: pe_ttm has 136,522 negative values, 9,680 > 1000
6. **Universe Issues**: 190 instruments with multiple entries, 56 instruments in panel but not universe

### Deliverables Created:
1. `/workspace/report.md` - Comprehensive audit report with recommendations
2. `/workspace/findings.json` - Structured findings with severity ratings
3. `/workspace/research_log.md` - This research log

### Time Used: ~9 minutes of 45-minute budget
### Conclusion: Dataset requires significant cleaning before factor research use