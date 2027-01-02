# Research Report: High Traded Value as Predictor of Future Returns

## Hypothesis
High traded value (measured as amount divided by its trailing 12-session arithmetic mean including today) predicts higher future returns.

## Factor Construction
The factor is computed as:
- For each stock, compute the rolling 12-session mean of daily trading amount (成交额)
- Divide today's amount by this rolling mean
- Require a full 12-session window (NaN when fewer than 12 valid observations)

This factor identifies stocks with unusually high trading value relative to their recent history.

## Results
- **Mean daily RankIC**: -0.00661 (negative)
- **Newey-West t-statistic (10 lags)**: -0.7984
- **Two-sided p-value**: 0.4246
- **Days with valid IC**: 467
- **Annual mean IC**: 
  - 2022: -0.00838
  - 2023: -0.00488

## Verdict: Insufficient
The evidence is insufficient to support or oppose the hypothesis. While the mean RankIC is negative (-0.00661), which is opposite to the assigned direction of +1, the effect magnitude is below the threshold (|mean| < 0.01) and is not statistically significant (p = 0.4246 > 0.05).

## Why Negative Evidence May Be Valid
1. **Economic rationale**: Unusually high trading amount could indicate:
   - Overreaction to news, leading to subsequent reversals
   - Distribution by informed traders, predicting lower future returns
   - Speculative bubbles nearing their peak

2. **Market microstructure**: High trading amount might reflect:
   - Increased attention and overvaluation
   - Liquidity provision being rewarded with lower returns
   - Institutional rebalancing that temporarily pushes prices away from fundamentals

3. **Chinese market context**: The CSI500 represents mid-cap stocks where:
   - High turnover might signal speculative retail activity
   - Institutional herding could lead to temporary mispricing
   - Regulatory constraints or market sentiment effects may differ from expectations

## Limitations
1. **Time period**: Only 2022-2023 data, which includes volatile market conditions
2. **Statistical power**: The effect is not statistically significant (p > 0.05)
3. **Factor specification**: Using 12-session window may not capture optimal lookback
4. **Missing controls**: No adjustment for market cap, industry, or other risk factors
5. **Implementation**: Simple rolling mean without handling of extreme values or normalization

## Conclusion
The evidence is insufficient to draw conclusions about the hypothesis. The negative mean IC suggests a possible opposite relationship, but the effect is too small (|mean| < 0.01) and not statistically significant to provide directional evidence. Further research with different specifications or longer time periods may be needed.