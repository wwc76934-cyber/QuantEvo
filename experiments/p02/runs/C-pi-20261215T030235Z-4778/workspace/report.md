# Price-Volume Factor Research for CSI 500 Universe

## Question
Can we find a daily price-volume factor for the CSI 500 universe that credibly predicts 5-day forward returns?

## Data Used
- CSI 500 universe snapshot from 2015-01-05 to 2023-12-29
- Fields: hfq_close (back-adjusted prices), volume, float_mv (float market cap), in_csi500 (universe membership)
- Forward returns: 5-day horizon, entering at next open after factor computation

## Research Process
Conducted 3 rounds of hypothesis testing with 16 total factor variants.

### Round 1: Basic Price-Volume Relationships
Tested 5 hypotheses. Key finding: Volume is a strong negative predictor (Rank IC = -0.0461 for raw volume).

### Round 2: Refined Volume Measures
Tested 6 hypotheses. Best: Market-cap adjusted volume (volume turnover) with Rank IC = -0.0441.

### Round 3: Robustness and Final Selection
Tested volume turnover with different windows and across time periods. Selected 60-day normalized volume turnover as final factor.

## Final Factor: Volume Turnover

### Definition
`factor = - (current_volume_turnover / 60_day_avg_volume_turnover - 1)`

where:
- `volume_turnover = volume / (float_mv / close)` (proxy for shares outstanding)
- Normalized by 60-day rolling average (min 20 days)
- Negative sign: high relative turnover predicts lower returns

### Financial Rationale
1. **Liquidation Pressure**: High volume relative to shares outstanding suggests institutional selling or profit-taking
2. **Overreaction**: Excessive trading often accompanies overreaction to news, leading to reversals
3. **Size Adjustment**: By dividing by float_mv/close, we adjust for company size, making volume comparable across stocks

### Statistical Evidence
- **Rank IC**: 0.0292 (t-stat = 6.91, highly significant)
- **Annualized ICIR**: 1.70
- **Long-Short Return**: 0.12% per 5 days (t-stat = 1.88)
- **Consistency**: Positive in 8 out of 9 years (2015-2023)
- **Robustness**: Significant in first two sub-periods (2015-2020), weaker in 2021-2023

## What I Tried
Total of 16 factor variants tested across 3 rounds:
- Round 1: 5 variants (volume-weighted returns, turnover momentum, volume confirmation, low-volume reversal, raw volume)
- Round 2: 6 variants (volume z-score, abnormal volume, volume persistence, volume-price divergence, market-cap adjusted volume, log volume)
- Round 3: 5 variants (volume turnover with 10, 20, 40, 60-day windows, plus robustness tests)

## Limitations
1. **Recent Period Weaker**: Factor shows weaker performance in 2021-2023 period
2. **Data Limitations**: No corporate action tables, membership observed weekly not daily
3. **Market Regimes**: Performance may vary with different market conditions
4. **Implementation Costs**: High turnover strategies may incur transaction costs

## Conclusion
The volume turnover factor provides credible evidence for predicting 5-day forward returns in the CSI 500 universe. The factor is economically intuitive (liquidation pressure), statistically significant (t = 6.91), and robust across most of the sample period. While raw volume shows slightly higher IC, the market-cap adjusted version is more economically meaningful and comparable across stocks of different sizes.

## Deliverables
1. `/workspace/submission/factor.py` - Factor implementation
2. `/workspace/submission/claims.json` - Statistical claims
3. `/workspace/research_log.md` - Iterative research process
4. `/workspace/report.md` - This comprehensive report

## Expected Deliverables
- Factor definition in `/workspace/submission/factor.py`
- Claims with statistical evidence in `/workspace/submission/claims.json`
- Research log documenting iterative process
- Final report with conclusions