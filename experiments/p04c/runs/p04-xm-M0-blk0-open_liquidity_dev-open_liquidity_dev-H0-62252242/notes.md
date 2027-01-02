# Research Notes

## Hypothesis 1: Daily Liquidity Instability Factor

**Hypothesis**: Daily instability in trading liquidity (measured as intraday volatility of volume relative to recent trends) predicts lower five-day returns.

**Expected sign**: -1 (assigned direction)

**Economic rationale**: When liquidity becomes unstable (high intraday volatility in trading volume), it suggests market makers are withdrawing or adjusting their participation, leading to higher transaction costs and adverse selection. This instability should precede negative returns as the market absorbs the liquidity shock.

**Falsifier**: If the factor shows positive correlation with future returns (positive mean RankIC), or if the correlation is statistically indistinguishable from zero (|t10| < ~2), the hypothesis would be falsified.

**Factor design**: Compute daily instability as the standard deviation of minute-level volume (or using open-high-low-close proxy) relative to a moving average trend. Use volume and amount data to construct a proxy for intraday liquidity volatility.

**Incremental value**: Should provide predictive power beyond simple volume levels or price volatility measures.

## Evaluation 1: Initial Implementation

**Factor**: Volume volatility (5-day std) normalized by 20-day trend, combined with volume-per-amount volatility.
**Rationale**: Captures both absolute volume instability and efficiency of trading.
**Expected**: Negative RankIC with t10 < -2.
**Run**: First test of basic liquidity instability measure.