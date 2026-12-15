# Factor Evaluation Report

## Hypothesis
High traded value (amount) relative to its recent 12-session average predicts HIGHER future returns over a 5-day horizon.

## Factor Construction
The factor is computed as: `amount_t / mean(amount_{t-11}...amount_t)` where the denominator is the trailing 12-session mean including the current day. This measures whether today's traded value is high relative to its recent average.

## Results Summary
- **Mean daily RankIC**: -0.00786 (negative)
- **t-stat (Newey-West, 10 lags)**: -0.971
- **p-value (two-sided)**: 0.331
- **Days with valid observations**: 477
- **Annual mean IC**: 
  - 2022: -0.0107
  - 2023: -0.00496

## Verdict: Insufficient Evidence

The factor shows a **negative** mean IC (-0.00786), which is opposite to the assigned positive direction. However, the p-value of 0.331 exceeds the 0.05 significance threshold, indicating the result is not statistically significant.

## Why Negative Evidence May Be Valid

1. **Statistical insignificance**: The t-stat of -0.971 suggests the negative IC could be due to random chance rather than a genuine predictive relationship.

2. **Economic rationale for negative relationship**: High traded value relative to recent average could indicate:
   - **Overbought conditions**: Stocks with unusually high trading volume may be experiencing speculative buying that leads to subsequent price reversals
   - **Information dissemination**: High volume may reflect news dissemination, after which prices adjust efficiently
   - **Liquidity premium**: Stocks with consistently high volume may command a liquidity premium, but spikes could indicate temporary overvaluation

3. **Data limitations**:
   - The panel covers only 2022-2023, a period with specific market conditions
   - CSI500 constituents may exhibit different behavior than broader market
   - No adjustment for market cap or other risk factors

4. **Factor construction considerations**:
   - Using a 12-session window may not capture the optimal lookback period
   - The factor doesn't account for absolute magnitude, only relative changes
   - No normalization across stocks with different average trading volumes

## Limitations

1. **Time period**: Only 2 years of data (2022-2023) limits generalizability
2. **Horizon**: Fixed 5-day horizon may not be optimal for this factor
3. **Missing data**: No imputation of NaN values may bias results
4. **Single market**: CSI500-only analysis may not generalize to other markets
5. **No risk adjustment**: Raw returns without controlling for market, size, or other factors

## Conclusion
The evidence does not support the hypothesis that high traded value relative to recent average predicts higher future returns. The negative but insignificant IC suggests either no predictive relationship or a weak negative relationship that requires further investigation with longer time series and additional controls.