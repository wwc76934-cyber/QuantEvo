# Factor Evaluation Report

## Hypothesis
High traded value (amount) relative to its recent average predicts higher future returns over a 5-day horizon.

## Factor Construction
We compute daily factor as `amount / rolling_mean(amount, window=12, min_periods=12)`, where `rolling_mean` is the arithmetic mean of the past 12 sessions including the current day. If fewer than 12 valid observations are available, the factor is set to NaN. The factor is further masked to only include observations where the stock is a member of the CSI500 index and is tradable (using the `in_csi500` and `tradable` flags). The resulting factor is a cross-sectional signal that measures whether today's traded value is high relative to its recent history.

## Evaluation Results
- Number of days with valid factor and forward returns: 467
- Mean daily RankIC: -0.00661
- Newey-West t-statistic (10 lags): -0.798
- Two-sided normal p-value: 0.425
- Annual mean IC: -0.00838 (2022), -0.00488 (2023)

## Verdict
**Insufficient evidence** to support or oppose the hypothesis.

### Criteria
The evaluation framework requires:
1. At least 100 days of data (satisfied, 467 days)
2. Absolute mean RankIC ≥ 0.01 (not satisfied, |mean| = 0.0066)
3. Two-sided normal p ≤ 0.05 (not satisfied, p = 0.425)

Since neither the magnitude nor the statistical significance threshold is met, the evidence is deemed insufficient to draw a directional conclusion.

## Why Negative Evidence May Be Valid
The observed negative mean RankIC (though not statistically significant) suggests that, in the 2022–2023 CSI500 sample, higher traded value relative to recent history tended to be followed by slightly lower returns over the next five days. This could be due to several reasons:

1. **Market conditions**: The sample period (2022–2023) may have been dominated by mean‑reversion or liquidity‑driven patterns that differ from longer‑term historical relationships.
2. **Factor specification**: The simple 12‑session rolling window may not capture the appropriate time scale for traded value signals; different window lengths or a volume‑weighted average could yield different results.
3. **Survivorship and inclusion bias**: The CSI500 panel already excludes stocks that left the index during the period, potentially affecting the cross‑sectional relationship.
4. **Transaction costs and market impact**: High traded value might reflect increased selling pressure or institutional rebalancing that temporarily depresses prices, leading to negative short‑term returns.
5. **Noise**: The signal may be weak and easily overwhelmed by other factors, especially over a 5‑day horizon.

## Limitations
- **Short sample**: Only two years of data limit the power to detect a persistent effect.
- **Horizon choice**: The 5‑day forward return may not align with the economic intuition behind the factor.
- **Missing data handling**: The factor is set to NaN when the rolling window contains insufficient observations, which reduces the sample size, especially early in the period.
- **No adjustment for market regime**: The analysis does not control for market volatility, sector rotation, or other regime‑dependent effects.

## Conclusion
While the computed factor shows a slight negative association with future returns in the given sample, the association is neither economically large nor statistically significant. Therefore, we cannot claim supportive or opposing evidence for the hypothesis. Further investigation with a longer history, alternative factor definitions, and robustness checks across sub‑periods would be needed to draw firmer conclusions.