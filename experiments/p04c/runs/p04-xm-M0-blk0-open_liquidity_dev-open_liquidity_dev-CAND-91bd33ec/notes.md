# Research Notes

## Hypothesis: Daily Liquidity Instability Predictor

**Hypothesis**: Higher daily instability in trading liquidity predicts LOWER five-day returns.

**Economic rationale**: When liquidity becomes unstable (large day-to-day changes in volume/amount relative to typical levels), it may signal:
1. Increased transaction costs and market frictions
2. Reduced market depth and higher price impact
3. Potential information asymmetry or uncertainty
4. Market maker withdrawal or reduced participation

**Expected sign**: -1 (negative relationship between liquidity instability and future returns)

**Falsifier**: If the relationship is positive (higher instability predicts higher returns) or statistically insignificant, the hypothesis would be falsified.

**Measure design**: I'll compute daily liquidity instability as the absolute percentage change in volume and amount, normalized by recent volatility and adjusted for typical daily patterns.

**Key considerations**:
- Use both volume and amount to capture different dimensions of liquidity
- Account for day-of-week effects in trading activity
- Normalize by recent volatility to avoid conflating with price volatility
- Focus on relative instability rather than absolute levels

**Incremental value test**: Compare against basic volatility and reversal signals to ensure the measure adds predictive power beyond these known factors.

**Stability checks**: Verify consistency across different market regimes and years.

**Extreme signal validation**: Examine whether extreme instability events align with economic narratives (e.g., market stress periods, regulatory changes, major news events).