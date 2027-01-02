# Price-Volume Relationship Exploration

## Hypothesis 1: Volume-Price Divergence Signal

**Formula**: 
signal = (volume_t / volume_ma20_t) * (close_t / close_ma20_t - 1)

Where:
- volume_ma20 = 20-day moving average of volume
- close_ma20 = 20-day moving average of close price

**Rationale**: 
When both volume and price are above their recent averages, it suggests strong momentum. The product amplifies the signal when both are elevated. Higher values indicate stronger buying pressure, which should predict higher returns.

**Alternatives considered**:
1. Simple volume change: volume_t / volume_{t-1} - 1
2. Volume-weighted price change: (close_t - close_{t-1}) * volume_t
3. Volume acceleration: (volume_t / volume_{t-1}) / (volume_{t-1} / volume_{t-2})

**Results**:
- Mean RankIC: -0.0219 (negative, opposite to assigned +1 direction)
- Newey-West t(10): -1.54
- p-value: 0.124 > 0.05 (not significant)
- |Mean|: 0.0219 > 0.01 (magnitude sufficient)
- Days: 484 > 100

**Interpretation**: The signal shows negative predictive power, suggesting that when both volume and price are elevated relative to recent averages, it actually predicts lower future returns. This could indicate overbought conditions or profit-taking after strong moves.

**Stopping reason**: Negative sign relative to assigned direction, not statistically significant.

---

## Hypothesis 2: Volume-Adjusted Price Momentum

**Formula**:
signal = (close_t / close_ma5_t - 1) * log(volume_t / volume_ma5_t)

Where:
- close_ma5 = 5-day moving average of close price  
- volume_ma5 = 5-day moving average of volume
- log transform reduces extreme volume values

**Rationale**:
Short-term price momentum amplified by contemporaneous volume. The log transform makes the volume component more symmetric. Higher values indicate strong price increase with high volume support.

**Alternatives**:
1. Raw product without log
2. Using open-to-close returns instead of close-to-ma
3. Different lookback periods (3, 10, 20 days)

**Stopping reason**: Second attempt - refining the signal construction.

---

## Hypothesis 3: Normalized Volume-Price Interaction

**Formula**:
signal = zscore(volume_t) * zscore(close_t / close_ma10_t)

Where:
- zscore(x) = (x - mean(x_last20)) / std(x_last20)
- close_ma10 = 10-day moving average

**Rationale**:
Normalizing both components reduces scale dependency. The product captures whether volume and price deviations align. Positive product suggests coordinated moves.

**Alternatives**:
1. Different normalization windows (5, 20, 50 days)
2. Using rank instead of zscore
3. Adding sign(price_change) to volume zscore

**Stopping reason**: Third attempt - addressing scale issues.

---

## Hypothesis 4: Volume-Scaled Price Reversal

**Formula**:
signal = -1 * (close_t / close_{t-1} - 1) * (volume_t / volume_ma20_t)

**Rationale**:
Contrarian approach: high volume on down days might indicate overselling, predicting reversal. But assigned direction is +1, so this would need negative coefficient.

**Alternatives**:
1. Absolute price change instead of signed
2. Volume ratio squared for stronger nonlinearity

**Stopping reason**: Direction mismatch with assignment - need positive relationship.

---

## Hypothesis 5: Volume-Price Trend Consistency

**Formula**:
signal = sign(close_t - close_ma20_t) * (volume_t / volume_ma20_t)

Where sign() returns +1 if price above MA, -1 if below.

**Rationale**:
Volume should confirm price trend. When price is above MA (bullish) and volume is high relative to average, stronger bullish signal.

**Alternatives**:
1. Using 0.5/0.5 threshold instead of sign
2. Exponential weighting for more recent observations

**Stopping reason**: Final attempt within constraints.