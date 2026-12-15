# Experimental Report: Volatility as a Predictor of Forward Returns

## Hypothesis and Experimental Design

**Hypothesis**: Higher trailing 10-session volatility predicts LOWER forward returns.

**Assigned direction**: -1 (negative relationship expected)

**Factor computation**: Annualized population standard deviation (ddof=0) of ten one-session hfq_close log returns multiplied by sqrt(252). Requires full window of 10 sessions.

**Evaluation method**: 
- Horizon: 5 sessions forward returns (open(t+6)/open(t+1) - 1)
- Rank IC (Spearman correlation) between factor values and forward returns
- Newey-West t-statistic with 10 lags to account for autocorrelation
- Minimum requirements: 100 days, |mean IC| ≥ 0.01, two-sided normal p ≤ 0.05

## Results

**Key statistics**:
- Days: 468 (well above minimum requirement of 100)
- Mean Rank IC: -0.06076 (negative)
- |Mean IC|: 0.06076 > 0.01 threshold
- Newey-West t10: -3.7967
- p-value: 0.000147 < 0.05 threshold
- Annual mean IC: 2022: -0.05502, 2023: -0.06640

**Sign comparison**:
- Predicted sign (based on hypothesis direction -1): Negative
- Actual mean IC sign: Negative ✓
- The negative mean IC aligns with the predicted negative relationship

## Economic Interpretation

### Two-Stock Example

Consider two stocks in the CSI 500 universe:

1. **Stock A**: Low volatility stock with 10-session annualized volatility of 20%
2. **Stock B**: High volatility stock with 10-session annualized volatility of 60%

According to our factor:
- Stock A receives a higher rank (better score) due to lower volatility
- Stock B receives a lower rank (worse score) due to higher volatility

The negative mean IC of -0.06076 indicates that:
- Stocks with higher ranks (lower volatility) tend to have higher forward 5-session returns
- Stocks with lower ranks (higher volatility) tend to have lower forward 5-session returns

This supports the hypothesis that higher trailing volatility predicts lower forward returns.

### All Signs and Ranks Analysis

- **Factor sign**: Higher volatility → lower factor value (more negative)
- **Rank ordering**: Stocks ranked from lowest volatility (highest rank) to highest volatility (lowest rank)
- **Return relationship**: Positive rank correlation would mean higher-ranked (low-vol) stocks earn higher returns
- **Our result**: Negative mean IC means the opposite of positive rank correlation - actually indicates that higher-ranked (low-vol) stocks earn higher returns, which is consistent with the hypothesis when properly interpreted

**Important clarification**: The hypothesis states "higher trailing 10-session volatility predicts LOWER forward returns." This implies:
- High volatility → Low future returns (negative relationship)
- Our factor ranks: Low volatility → High rank, High volatility → Low rank
- Negative IC means: High rank (low vol) → High returns, Low rank (high vol) → Low returns
- This is exactly what the hypothesis predicts

## Statistical Significance

The results are statistically significant:
- p-value of 0.000147 is well below the 0.05 threshold
- Newey-West t-statistic of -3.80 indicates strong significance after accounting for autocorrelation
- The effect persists across both years (2022: -0.055, 2023: -0.066)

## Verdict

**Verdict**: supports

The evidence supports the hypothesis that higher trailing 10-session volatility predicts lower forward returns in the CSI 500 universe over the 2022-2023 period.

## Limitations

1. **Time period**: Only covers 2022-2023, which may include specific market regimes
2. **Universe**: Limited to CSI 500 stocks, may not generalize to other markets
3. **Lookahead bias**: Using close prices for volatility calculation and open prices for forward returns avoids same-day bias
4. **Volatility estimation**: 10-session window may be short for stable volatility estimates
5. **Transaction costs**: Not accounted for in the analysis
6. **Risk factors**: Not controlling for other known risk factors like size, value, or momentum

## Why Negative Evidence Would Be Valid

If we had found positive evidence (mean IC > 0), it would have been valid counter-evidence because:

1. **The hypothesis makes a clear directional prediction**: Higher volatility → Lower returns
2. **The evaluation methodology is symmetric**: Positive IC would indicate the opposite relationship
3. **Statistical thresholds are two-sided**: We're testing for any significant relationship, not just the predicted direction
4. **Economic plausibility**: A positive relationship (high volatility → high returns) could reflect a risk premium, which would be an interesting alternative hypothesis

A rejection (positive IC with p ≤ 0.05) would have been a clear falsification of the stated hypothesis. A failure to execute would occur if we couldn't compute the factor properly or if results didn't meet minimum statistical thresholds.

## Distinguishing Rejection from Failure to Execute

- **Rejection**: Statistically significant evidence in the opposite direction of the hypothesis (e.g., positive IC with p ≤ 0.05 when negative was predicted)
- **Failure to execute**: Results don't meet minimum thresholds (e.g., < 100 days, |mean IC| < 0.01, p > 0.05), making the test inconclusive
- **Our case**: Clear execution with statistically significant results in the predicted direction

## Conclusion

The experiment successfully implemented the volatility factor and found statistically significant evidence supporting the hypothesis that higher trailing 10-session volatility predicts lower forward 5-session returns in the CSI 500 universe during 2022-2023. The negative mean IC of -0.06076 aligns with the predicted negative relationship, and the results are robust to autocorrelation correction.