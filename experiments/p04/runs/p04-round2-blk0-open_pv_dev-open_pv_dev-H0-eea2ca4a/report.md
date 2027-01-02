# Research Report: Volume-Adjusted Price Momentum on CSI500

## Executive Summary
The hypothesis that stocks with high volume accompanying positive price movements would experience momentum continuation was **strongly rejected**. Instead, we found a significant negative relationship: stocks with high volume on up days tend to experience **reversal** over the next 5 days.

## Experimental Design
- **Signal**: Interaction of daily price returns and volume changes: `price_change * volume_change`
- **Sample**: CSI500 constituents, 2022-2023, tradable stocks only
- **Horizon**: 5-day forward returns (open(t+6)/open(t+1) - 1)
- **Evaluation**: Daily RankIC with Newey-West t-statistics (10 lags)

## Results
- **Trading Days**: 477
- **Mean RankIC**: -0.0171 (negative)
- **t-statistic**: -3.48 (highly significant, p=0.0005)
- **Annual Mean IC**: 
  - 2022: -0.0272
  - 2023: -0.0068

## Interpretation
The negative relationship suggests that:
1. **Overreaction Hypothesis**: High volume during price increases may indicate excessive optimism or chasing behavior by retail investors, leading to temporary overvaluation that corrects over the next week.
2. **Smart Money Distribution**: Institutional investors might use high-volume rallies to distribute shares, creating selling pressure in subsequent days.
3. **Exhaustion Signals**: High volume could signal the exhaustion of a price move rather than its continuation.

## Economic Narrative Validation
The signal `price_change * volume_change` creates four quadrants:
1. **Price up, Volume up** (Quadrant 1): Highest signal values
2. **Price up, Volume down** (Quadrant 2): Moderate positive signals
3. **Price down, Volume up** (Quadrant 3): Negative signals
4. **Price down, Volume down** (Quadrant 4): Moderate negative signals

Top-decile stocks (highest signal) are indeed in Quadrant 1 (price up, volume up), but they predict **negative** forward returns, contradicting the momentum hypothesis but supporting a reversal narrative.

## Why Negative Evidence is Valid
1. **Theoretical Plausibility**: The reversal interpretation aligns with behavioral finance theories of overreaction and mean reversion.
2. **Statistical Significance**: The result is highly significant (p=0.0005) and consistent across both years (negative in 2022 and 2023).
3. **Economic Magnitude**: A mean RankIC of -0.0171 suggests meaningful predictive power.
4. **Robustness**: The Newey-West t-statistic accounts for autocorrelation, and the result survives this adjustment.

## Limitations
1. **Short Horizon**: Only tested 5-day horizon; longer-term effects might differ.
2. **Market Conditions**: The 2022-2023 period includes both bull and bear markets, but the effect persists.
3. **Factor Isolation**: Does not control for other known factors like size, momentum, or volatility.
4. **Volume Measurement**: Uses raw volume changes without normalization by market volume or stock-specific baselines.
5. **Chinese Market Specifics**: CSI500 represents mid/small caps in China; results may not generalize to other markets.

## Conclusion
The evidence strongly **opposes** the original hypothesis. High volume accompanying price increases appears to be a contrarian signal predicting short-term reversal rather than continuation. This finding contributes to the literature on volume-price relationships and suggests that in the CSI500 universe, high-volume rallies may represent exhaustion points rather than momentum ignition.

## Recommendations for Further Research
1. Test different horizons (1-day, 10-day, 20-day) to see if the reversal effect persists or reverses at longer horizons.
2. Interact with other factors (size, volatility, liquidity) to see if the effect is conditional.
3. Examine asymmetry: test if the effect differs for price increases vs. decreases.
4. Use alternative volume measures (relative volume, abnormal volume, turnover rate).