# Daily Price-Volume Relationship Exploration

## Experiment 1: Volume-Adjusted Price Momentum

**Economic Hypothesis**: Stocks with high volume accompanying positive price movements (high volume on up days) experience stronger momentum continuation over the next 5 days due to increased attention and confirmation of positive sentiment. This suggests that volume validates price movements, and high volume on up days indicates stronger conviction behind the price move.

**Expected Sign**: +1 (higher signal predicts HIGHER 5-day forward returns)

**Falsification Condition**: If the mean RankIC is not significantly positive (|mean| < 0.01 or p > 0.05) or if the sign is negative, the hypothesis is falsified.

**Signal Construction**: 
- Daily price change: (close_t / close_{t-1} - 1)
- Daily volume change: (volume_t / volume_{t-1} - 1)
- Signal: price_change * volume_change (interaction term)
- Only compute for stocks that are tradable and in CSI500
- No look-ahead: using only information available at time t

**Economic Narrative**: 
- Quadrant 1 (price up, volume up): Strong positive signal - high conviction buying
- Quadrant 2 (price up, volume down): Weak positive signal - low conviction
- Quadrant 3 (price down, volume up): Strong negative signal - high conviction selling  
- Quadrant 4 (price down, volume down): Weak negative signal - low conviction

**Validation**: Check that top-decile stocks (highest signal) are predominantly in Quadrant 1 (price up, volume up).

**Result**:
- Days: 477
- Mean RankIC: -0.0171 (negative, opposite to hypothesis)
- t10: -3.48 (highly significant, p=0.0005)
- Annual mean IC: 2022: -0.0272, 2023: -0.0068

**Interpretation**: The negative sign suggests that stocks with high volume accompanying positive price movements actually experience **reversal** over the next 5 days, not continuation. This could indicate:
1. Price moves with high volume represent overreaction or exhaustion
2. Smart money might be distributing shares during high-volume rallies
3. Retail investors chasing performance create temporary price pressure that reverses

**Falsification**: Hypothesis is falsified - the evidence strongly opposes our initial expectation.

**Limitations**:
1. Assumes volume confirms price direction (not contrarian)
2. Does not account for market-wide volume trends
3. May be sensitive to outliers in volume changes
4. Assumes 1-day lag is sufficient for momentum effects
5. Does not control for other factors like size, volatility, or liquidity
6. May be capturing short-term mean reversion rather than momentum