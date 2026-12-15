# Exploratory Analysis Report: Price-Volume Momentum Factor

## Hypothesis Tested
The hypothesis tested was that stocks exhibiting **positive price momentum combined with declining trading volume** would continue to outperform in the short term (5-day horizon). This is based on the behavioral finance premise that:
- Price moves accompanied by declining volume may indicate steady institutional accumulation
- Such moves are less likely to be driven by speculative retail trading
- Quality fundamental improvements may be recognized slowly by the market
- Less crowded trades have more room for continued appreciation

## Factor Construction
The factor signal was computed as:
```
Signal = Normalized(5-day Price Return) × Normalized(-5-day Volume Change)
```
Where:
- **5-day Price Return**: Percentage change in adjusted close prices over 5 days
- **5-day Volume Change**: Change in log volume over 5 days (negative for declining volume)
- **Normalization**: Daily cross-sectional z-scoring
- **Multiplication**: Combines the two signals multiplicatively to identify stocks where both conditions align

## Results
- **Mean Daily RankIC**: 0.0175 (positive, as hypothesized)
- **Newey-West t-statistic (10 lags)**: 3.14
- **Two-sided p-value**: 0.0017 (statistically significant at 5% level)
- **Days with valid observations**: 473
- **Annual Mean IC**: 
  - 2022: 0.0289
  - 2023: 0.0061

## Statistical Significance
The factor shows statistically significant predictive power:
- p-value (0.0017) < 0.05 threshold for directional evidence
- |mean IC| (0.0175) > 0.01 minimum threshold
- Sufficient days (473) > 100 minimum requirement
- t-statistic magnitude (3.14) indicates robust significance after accounting for autocorrelation

## Why Negative Evidence Could Be Valid
If the results had shown negative IC (opposite to assigned direction), this could still be valid evidence because:

1. **Economic theory supports multiple mechanisms**: Price-volume relationships can work in both directions depending on market conditions:
   - High volume + momentum → continuation (herding behavior)
   - High volume + momentum → reversal (profit-taking, overbought conditions)
   - Low volume + momentum → continuation (steady accumulation)
   - Low volume + momentum → reversal (lack of conviction)

2. **Market regime dependence**: The same factor may work differently in:
   - Bull vs bear markets
   - High vs low volatility environments
   - Different monetary policy regimes

3. **Time horizon matters**: Short-term (5-day) vs long-term effects may differ:
   - Volume acceleration might predict immediate continuation but longer-term reversal
   - Different investor types operate at different horizons

4. **Sample-specific effects**: The 2022-2023 period includes unique market conditions:
   - Post-pandemic recovery and inflation concerns
   - Monetary policy tightening
   - Geopolitical uncertainties

## Limitations and Caveats

### 1. Data Limitations
- **Short time period**: Only 2022-2023 data available
- **Single market**: CSI500 China A-shares only
- **No out-of-sample test**: Factor developed and tested on same period
- **Limited universe**: Mid/small cap focus may not generalize to large caps

### 2. Statistical Limitations
- **Multiple testing**: Conducted 2 hypothesis tests without p-value adjustment
- **Look-ahead bias**: Knowledge of test period during factor development
- **Autocorrelation**: Daily ICs are correlated; Newey-West helps but doesn't eliminate all issues
- **Survivorship bias**: CSI500 membership changes over time

### 3. Economic Limitations
- **Transaction costs**: Not accounted for in IC calculation
- **Liquidity constraints**: May not be tradable at signal values
- **Risk factors**: Not controlled for other known risk premia
- **Implementation lag**: Assumes immediate execution at close

### 4. Instability Concerns
The factor shows notable instability:
- **Year-to-year variation**: IC dropped from 0.0289 (2022) to 0.0061 (2023)
- **Possible regime shift**: Different market conditions in the two years
- **Decay risk**: Effect may diminish as more participants exploit it

## Selection Risk Assessment
This exploratory analysis faces significant selection risk:

1. **Data mining**: Testing multiple hypotheses increases false discovery rate
2. **Overfitting**: Factor tailored to specific 2022-2023 patterns
3. **Publication bias**: Only reporting the successful hypothesis
4. **P-hacking**: Stopping after finding significant result
5. **Specification search**: Trying different parameterizations until significance found

## Conclusion
The exploratory analysis found statistically significant evidence supporting the hypothesis that stocks with positive price momentum and declining volume tend to continue outperforming over a 5-day horizon in the CSI500 universe during 2022-2023. However, this evidence should be interpreted with caution due to:
- Limited time period and single market
- Multiple testing concerns
- Instability across years
- Significant selection risks

Further validation would require:
- Out-of-sample testing on different time periods
- Testing in different markets and universes
- Controlling for known risk factors
- Accounting for transaction costs and implementation feasibility
- Multiple hypothesis testing corrections

**This is exploratory evidence only and should not be interpreted as a proven trading strategy or investment recommendation.**