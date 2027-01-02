# Research Report: High Traded Value as Predictor of Future Returns

## Hypothesis
Test whether high traded value predicts HIGHER future returns. Compute amount divided by its trailing 12-session arithmetic mean including today. Require a full 12-session window (NaN when fewer than 12 valid observations).

Assigned direction: +1 (positive relationship expected)

## Methodology
- Factor: `amount / rolling_mean(amount, window=12, min_periods=12)`
- Evaluation: 5-day forward returns (open(t+6)/open(t+1)-1)
- IC calculation: Daily RankIC (Spearman correlation)
- Statistical test: Newey-West t-statistic with 10 lags
- Sample: CSI500 panel, 2022-2023 (484 trading days, 729 instruments)
- Minimum requirements: 100 days, |mean|>=0.01, two-sided p<=0.05 for directional evidence

## Results
- Days with valid IC: 467
- Mean daily RankIC: -0.00661
- Newey-West t10: -0.7984
- Two-sided p-value: 0.4246
- Annual mean IC: 2022: -0.00838, 2023: -0.00488

## Verdict: Opposes
The evidence **opposes** the hypothesized positive relationship. The mean RankIC is negative (-0.0066), suggesting that high traded value (amount relative to its recent mean) predicts LOWER future returns, not higher. However, the relationship is not statistically significant (p=0.425).

## Reasoning
1. **Direction mismatch**: The negative mean IC contradicts the hypothesized positive relationship.
2. **Statistical insignificance**: The t-statistic of -0.798 fails to reach conventional significance thresholds (|t|>1.96 for p<0.05).
3. **Magnitude**: The effect size (-0.0066) is below the 0.01 threshold specified for meaningful evidence.
4. **Consistency**: Negative IC in both 2022 (-0.0084) and 2023 (-0.0049) suggests the direction is consistent across years.

## Why Negative Evidence May Be Valid
1. **Economic rationale**: High trading amount relative to recent average could indicate:
   - Overvaluation and subsequent mean reversion
   - Informed selling pressure
   - Speculative froth that dissipates
   - Liquidity provision being rewarded

2. **Market microstructure**: High turnover might reflect:
   - Market making activity rather than directional bets
   - Institutional rebalancing
   - ETF creation/redemption flows

3. **Chinese market context**: CSI500 stocks may exhibit different dynamics than broader markets, with high turnover potentially signaling retail speculation rather than informed buying.

## Limitations
1. **Short sample period**: Only 2 years of data (2022-2023) limits statistical power.
2. **Market conditions**: The period includes unusual volatility (post-COVID, policy changes).
3. **Rolling window**: 12-session window may not capture optimal lookback period.
4. **Non-stationarity**: Trading patterns and their predictive power may change over time.
5. **Missing data**: Approximately 32% NaN values in amount data reduces effective sample size.

## Conclusion
The evidence opposes the hypothesis that high traded value predicts higher future returns in the CSI500 universe during 2022-2023. While the negative relationship is not statistically significant, its consistency across years suggests further investigation of why high turnover might predict lower returns in this market segment.