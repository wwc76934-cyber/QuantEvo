# Factor Analysis Report: Volume Anomaly

## Hypothesis
The hypothesis tested is that "unusually high volume predicts HIGHER forward returns." Specifically, we compute volume divided by its trailing 20-session arithmetic mean (including today, full window) as a measure of unusual volume activity.

## Methodology
- **Factor definition**: `volume / rolling_mean(volume, window=20, min_periods=1)`
- **Data**: CSI500 panel (2022-2023) with daily observations
- **Evaluation**: 5-day forward returns using `open(t+6)/open(t+1)-1`
- **IC calculation**: Daily rank information coefficient (RankIC)
- **Statistical test**: Newey-West t-statistic with 10 lags
- **Sample period**: 484 trading days (2022-01-04 to 2023-12-29)

## Results
- **Mean RankIC**: -0.0068 (negative)
- **Newey-West t-statistic (10 lags)**: -0.856
- **Two-sided p-value**: 0.392
- **Absolute mean**: 0.0068 (< 0.01 threshold)
- **Days available**: 484 (> 100 minimum)

## Verdict: Insufficient
The evidence is insufficient to support or oppose the hypothesis because:
1. The absolute mean RankIC (0.0068) is below the 0.01 threshold required for directional evidence
2. The p-value (0.392) is above the 0.05 significance level
3. While we have sufficient sample size (484 days), the effect size is too small and statistically insignificant

## Why Negative Evidence May Be Valid
The negative mean RankIC (-0.0068) suggests that unusually high volume actually predicts slightly **lower** forward returns in this sample, which would oppose the assigned hypothesis if it were statistically significant. This negative evidence could be valid for several reasons:

1. **Information interpretation**: High volume might indicate informed selling rather than buying, leading to negative subsequent returns
2. **Liquidity provision**: Unusually high volume could represent liquidity provision by market makers who profit from spreads, not directional bets
3. **Overreaction**: High volume events might signal overreaction that corrects in subsequent periods
4. **Sample-specific effects**: The 2022-2023 period included unique market conditions (post-pandemic adjustments, monetary policy shifts) that may not reflect long-term relationships
5. **Factor specification**: The 20-day rolling window might not be optimal for capturing "unusual" volume in this market context

## Limitations
1. **Time period**: Only 2 years of data (2022-2023) limits generalizability
2. **Market regime**: The sample period may represent specific market conditions not representative of long-term relationships
3. **Factor construction**: Using a simple 20-day rolling mean may not adequately capture what constitutes "unusual" volume
4. **Horizon**: Fixed 5-day horizon may not be optimal for volume-based signals
5. **Chinese market specificity**: CSI500 stocks may have different volume-return dynamics than other markets
6. **Missing controls**: No adjustment for other known factors (size, momentum, etc.)

## Recommendations for Further Research
1. **Extended sample**: Test over longer time periods (10+ years)
2. **Alternative windows**: Test different rolling windows (5, 10, 30, 60 days)
3. **Conditional analysis**: Examine volume signals conditional on market regime or volatility
4. **Cross-validation**: Test in different market segments (large-cap, small-cap, different sectors)
5. **Combination with other signals**: Combine volume anomaly with price-based or fundamental signals