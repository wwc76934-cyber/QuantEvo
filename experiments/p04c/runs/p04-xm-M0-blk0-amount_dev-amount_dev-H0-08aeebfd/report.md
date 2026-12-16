# Experimental Report: High Traded Value as Predictor of Future Returns

## Hypothesis
High traded value (amount) relative to its recent 12-session mean predicts higher future returns.

## Factor Construction
Factor = Amount / Trailing 12-session arithmetic mean of amount (including current session)
- Requires full 12-session window (NaN when fewer than 12 valid observations)
- No imputation of missing values
- Applied to CSI 500 universe only

## Experimental Results
- **Period**: 2022-2023 (467 trading days)
- **Mean RankIC**: -0.00661
- **Newey-West t-statistic (10 lags)**: -0.7984
- **Two-sided p-value**: 0.42464
- **Annual Mean IC**: 2022: -0.0084, 2023: -0.0049

## Statistical Assessment Criteria
For directional evidence, we require:
1. At least 100 days of data ✓ (467 days available)
2. |Mean RankIC| ≥ 0.01 ✗ (0.00661 < 0.01)
3. Two-sided normal p ≤ 0.05 ✗ (0.42464 > 0.05)

## Verdict: Insufficient Evidence
The factor shows a weak negative relationship (mean RankIC = -0.00661) opposite to the hypothesized positive direction, but the effect size is below the 0.01 threshold and statistically insignificant (p = 0.42464).

## Why Negative Evidence May Be Valid
1. **Theoretical plausibility**: High trading volume/amount could indicate:
   - Distribution by informed sellers rather than accumulation by buyers
   - Overvaluation correction rather than momentum continuation
   - Liquidity provision rather than directional positioning

2. **Market microstructure**: In Chinese markets, high traded value might reflect:
   - Institutional rebalancing or index tracking flows
   - Retail speculation that tends to be contrarian
   - Regulatory constraints on position sizes

3. **Factor construction**: The 12-session mean normalization might:
   - Capture mean-reversion in trading activity
   - Reflect temporary liquidity shocks rather than persistent trends
   - Be influenced by calendar effects (month-end, quarter-end)

## Limitations
1. **Time period**: Only 2 years (2022-2023) which may not capture full market cycles
2. **Universe restriction**: CSI 500 only, excluding small caps and other segments
3. **Horizon**: Fixed 5-day forward returns may not match the optimal holding period
4. **Missing data**: No imputation may reduce statistical power
5. **Single factor**: No controls for other known predictors (size, momentum, volatility)
6. **Transaction costs**: Not accounted for in the analysis

## Distribution Characteristics
- **NaN rate**: 3.57% (reasonable coverage)
- **Factor distribution**: Median 0.8985, IQR [0.7123, 1.1626]
- **Quintile returns**: All quintiles show negative mean 5-day returns
- **Top decile concentration**: 72.22% in "price up, volume up" quadrant

## Recommendations for Further Research
1. Test alternative normalization windows (20, 60 sessions)
2. Examine sector-specific effects
3. Consider interaction with other factors (volatility, momentum)
4. Extend time period to include bull/bear markets
5. Analyze intraday patterns for high-traded-value stocks
6. Test alternative return horizons (1, 10, 20 days)