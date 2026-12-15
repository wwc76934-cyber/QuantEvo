# Research Report: Amount Deviation Factor

## Hypothesis
High traded value (amount) relative to its recent 12-session arithmetic mean (including today) predicts higher future returns.

## Factor Construction
The factor is computed as:
```
factor = amount_t / mean(amount_{t-11}, ..., amount_t)
```
where the rolling mean requires a full 12-session window (NaN when fewer than 12 valid observations).

## Results
- **Days with valid IC**: 467 (out of 484 total days)
- **Mean daily RankIC**: -0.00661
- **Newey-West t-statistic (10 lags)**: -0.7984
- **Two-sided p-value**: 0.4246
- **Annual mean IC**: 
  - 2022: -0.008377
  - 2023: -0.004879

## Verdict: Insufficient Evidence
The evidence does not meet the pre-specified thresholds for directional evidence:
1. **Sample size**: ✓ 467 days > 100 minimum
2. **Effect size**: ✗ |mean| = 0.00661 < 0.01 threshold
3. **Statistical significance**: ✗ p = 0.4246 > 0.05 threshold

Since neither the effect size nor statistical significance thresholds are met, the evidence is classified as "insufficient" rather than "opposes" the hypothesis.

## Interpretation
The negative mean RankIC (-0.00661) suggests a weak inverse relationship: higher traded value relative to recent history predicts *lower* future returns, opposite to the assigned direction (+1). However, this effect is:
1. Small in magnitude (below the 0.01 threshold)
2. Not statistically significant (p > 0.05)
3. Inconsistent across years (negative in both 2022 and 2023)

## Why Negative Evidence May Be Valid
1. **Market microstructure**: High trading amount relative to recent history could indicate:
   - Institutional profit-taking after price run-ups
   - Distribution phases where informed sellers are active
   - Elevated attention that attracts noise traders

2. **Liquidity dynamics**: Unusually high trading value might signal:
   - Overbought conditions
   - Temporary liquidity provision
   - Window dressing or quarter-end rebalancing

3. **Behavioral factors**: The "amount deviation" factor might capture:
   - Herding behavior that leads to short-term reversals
   - Attention-driven trading that is subsequently corrected
   - Market impact costs that erode returns

## Limitations
1. **Time period**: Only 2022-2023 data, which includes different market regimes (post-COVID, tightening cycles).
2. **CSI 500 universe**: Results may not generalize to broader markets.
3. **No controls**: No adjustment for other known factors (size, momentum, liquidity).
4. **Implementation details**: 
   - Simple rolling mean without exponential weighting
   - No adjustment for market-wide volume trends
   - Equal-weighted across all CSI 500 stocks
5. **Horizon**: Fixed 5-day forward returns may not capture longer-term effects.

## Conclusion
The factor shows a weak negative relationship that does not reach statistical or economic significance thresholds. Further research could explore:
- Different lookback windows (e.g., 5, 20, 60 sessions)
- Cross-sectional standardization of the factor
- Interaction with other market conditions
- Alternative normalization methods