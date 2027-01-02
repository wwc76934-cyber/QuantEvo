# Experiment 1

**Economic hypothesis**: Stocks with high volume relative to recent average volume and positive price momentum (close-to-close return) experience higher future returns, as high volume confirms the price trend (volume confirmation). The interaction of volume and price change captures informed trading.

**Expected sign**: Higher signal predicts HIGHER 5-day forward returns (direction +1).

**Falsification condition**: If rank IC is negative or insignificant (|mean| < 0.01 or two-sided normal p > 0.05), the hypothesis is not supported.

**Formula**: 
- Compute daily close-to-close return: ret = close_t / close_{t-1} - 1
- Compute volume ratio: vol_ratio = volume_t / rolling_mean(volume, window=20, min_periods=10) up to t-1 (to avoid look-ahead)
- Signal = ret * vol_ratio (elementwise multiplication). Higher ret and higher vol_ratio produce higher signal.
- Ensure no look-ahead: rolling mean uses past volume only (shift). For first window, use available data.
- Missing values propagate NaN.

**Check quadrants**: 
- High ret, high vol_ratio => high signal (expected high future returns)
- High ret, low vol_ratio => medium signal
- Low ret, high vol_ratio => low signal (negative ret * high vol => negative signal)
- Low ret, low vol_ratio => medium low signal

**Validation**: Top decile stocks should be those with both high ret and high vol_ratio.

**Potential issues**: Volume ratio may be skewed by outliers; we could use log ratio. Also, volume and returns may have different scales; multiplication may overweight returns. Could standardize each cross-sectionally? However, rank IC uses ranks, so monotonic transformation is fine.

**Alternative hypothesis**: Volume alone may be negatively correlated with future returns (liquidity provision). But direction assigned +1, we need positive relationship.

**Data period**: 2022-2023, CSI500 members only.

**First submission**: Run factor.py with compute function, evaluate, record results.