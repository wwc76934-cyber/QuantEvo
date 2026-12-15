# Research Log

## 2025-03-20 Initial Setup
- Loaded quant-research skill and data documentation
- Data covers 2015-01-05 to 2023-12-29 (2190 trading days)
- CSI 500 membership tracked weekly
- Will use hfq_close for return calculations
- Next: Explore data coverage and test basic reversal factors

## 2025-03-20 First Exploration
- Quantevo tools working
- Tested 1-week, 2-week, 3-week, 4-week reversal factors predicting 5-day forward returns
- Initial results show ALL reversal factors are predictive!
- Rank IC increases with lookback period: 1w: 0.025, 2w: 0.032, 3w: 0.036, 4w: 0.039
- All t-stats > 4.7 (highly significant)
- Long-short returns positive for all: 1w: 0.185%, 2w: 0.195%, 3w: 0.223%, 4w: 0.256%
- 2018 shows weakest performance (negative rank IC for 1w-3w)

## 2025-03-20 Combined Factor Test
- Combined factor (average of 1-4 week reversals): Rank IC 0.0382, t-stat 6.02, long-short 0.236%
- Year-by-year: Strong in 2015 (0.112), 2016 (0.072), weak in 2018 (-0.004)
- Pre-2018: Rank IC 0.0687 (t=6.08)
- 2018: Rank IC -0.0040 (t=-0.22) - factor doesn't work in bear market
- Post-2018: Rank IC 0.0283 (t=3.48) - still positive but weaker
- Different horizons: works best at 3-5 day horizon

## 2025-03-20 Momentum Comparison & 2018 Analysis
- Momentum factor (positive past 4-week returns) has NEGATIVE Rank IC -0.0388 (t=-6.06)
- Reversal works opposite to momentum as expected
- 2018 monthly analysis: negative in Jan (-0.061), positive in Feb (0.131), mostly negative
- Weighted combination (more weight to longer lookbacks): Rank IC 0.0392 (t=6.11), slightly better
- Key insight: Reversal works well except in 2018 bear market

## 2025-03-20 Final Factor Evaluation
- Final factor: weighted average of 1-4 week reversals (weights 1,2,3,4)
- Rank IC: 0.0392 (t=6.11) - highly significant
- Long-short: 0.2413% per 5-day period
- Annualized: ~12.06%
- Turnover: 18.67%
- Excluding 2018: Rank IC 0.0442
- Factor correlations: final factor highly correlated with longer reversals (0.92 with 4-week)
- Quantile returns show monotonic pattern (Q1 negative, Q5 positive)

## 2025-03-20 Research Complete
- Total trials: 10
- Hypothesis SUPPORTED with strong evidence
- Deliverables created: report.md, research_log.md, submission/factor.py, submission/claims.json
- Key finding: Short-term reversal predicts 5-day returns in CSI 500, except in 2018 bear market
- Economic significance: ~12% annualized returns achievable
- Recommendation: Use weighted reversal factor but monitor for regime changes