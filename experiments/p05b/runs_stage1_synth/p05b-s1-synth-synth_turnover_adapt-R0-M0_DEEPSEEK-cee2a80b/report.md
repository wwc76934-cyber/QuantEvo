# Quantitative Research Report: Synthetic Multi-Round Adaptation (Tier 3)

## Executive Summary
This research successfully addressed the high turnover problem of a 3-day short-term reversal signal (`-ret3`) by developing a composite factor that combines reversal with a low-turnover signal. The final factor generates:
- **RankIC**: 0.05601 (t=3.4471, p=0.00057)
- **After-fee excess return**: 0.0281 (IR=0.752)
- **Turnover**: 11.27 (reduced from 16.25)
- **Strong incremental value** after controlling for size, industry, beta, and other common factors

## Research Process

### Iteration 1: Baseline Short-Term Reversal
**Hypothesis**: 3-day reversal (`-ret3`) should show positive RankIC with direction +1.

**Results**:
- RankIC: 0.02356 (t=1.66, p=0.0969)
- Implied turnover: 16.78
- Backtest (1x fee): Ann_Excess = -0.0333, IR = -0.625

**Insight**: While the signal showed positive RankIC, high turnover destroyed after-fee returns.

### Iteration 2: Smoothed Longer-Horizon Reversal
**Hypothesis**: Smoothing with longer lookback (10-day) and moving average would reduce turnover.

**Results**:
- RankIC: -0.01065 (negative, not significant)
- Turnover: 15.78 (slightly reduced)
- **Problem**: Longer-horizon reversal lost predictive power, suggesting the effect is specific to very short horizons.

### Iteration 3: Composite Factor with Low Turnover
**Hypothesis**: Combine short-term reversal with low-turnover signal to balance alpha generation with turnover control.

**Implementation**: Equal-weighted combination of ranked `-ret3` and ranked negative 60-day average turnover.

**Results**:
- RankIC: 0.05601 (t=3.4471, p=0.00057) - **more than double original**
- Turnover: 11.22 (implied), 11.27 (actual) - **30% reduction**
- Backtest (1x fee): Ann_Excess = 0.0281, IR = 0.752 - **dramatic improvement**

## Factor Characteristics

### Statistical Properties
- **Mean RankIC**: 0.05601 (highly significant)
- **Sub-period stability**: First half 0.04396, second half 0.06806 (consistent)
- **Volatility regimes**: Works in both high (0.03787) and low (0.07771) volatility
- **Daily autocorrelation**: 0.7845
- **Biweekly autocorrelation**: 0.4516 (vs 0.0025 for raw reversal)

### Incremental Value
- **After size/industry/beta controls**: Residual IC = 0.06726 (t=6.214)
- **After full controls**: Residual IC = 0.03108 (t=3.414)
- **Baseline correlations**: 
  - `low_turn60`: 0.6787 (expected, from component)
  - `ret5`: -0.4821 (reversal component)
  - `log_float_mv`: -0.085 (slight small-cap tilt)

### Strategy Performance
- **0x fee**: Ann_Excess = 0.0623, IR = 1.68
- **1x fee**: Ann_Excess = 0.0281, IR = 0.752  
- **2x fee**: Ann_Excess = -0.0052, IR = -0.138
- **Max Drawdown**: -0.1238
- **Ex-post Beta**: 1.006

## Mechanism & Causality

### Why It Works
1. **Reversal component** (`-ret3`): Captures short-term mean reversion, a well-documented anomaly
2. **Low-turnover component**: Reduces trading costs and provides stability
3. **Rank-based combination**: Preserves cross-sectional ordering while reducing extreme positions
4. **Synergistic effect**: Low-turnover stocks may exhibit stronger reversal due to reduced liquidity

### Causality Verification
- **Causality check**: PASSED (max_abs_diff = 0.0)
- **No lookahead**: All computations use only past data (shifts, rolling means)
- **Active universe masking**: Properly handles tradable and CSI500 membership

## Limitations & Future Research

### Limitations
1. **Single-year synthetic data**: Results need verification on longer historical panels
2. **Equal weighting**: Could be optimized with dynamic weights based on regime
3. **Simple combination**: More sophisticated blending (residualization, conditional weights) may improve further
4. **Synthetic universe**: 60 stocks may not fully represent real market microstructure

### Future Directions
1. **Parameter optimization**: Test different reversal horizons (1-5 days) and turnover windows
2. **Dynamic weighting**: Adjust reversal/low-turnover mix based on market conditions
3. **Additional signals**: Incorporate other low-turnover enhancing factors (liquidity, volatility)
4. **Real panel validation**: Test on full CSI500 historical data with execution simulation

## Conclusion
The research successfully demonstrates that combining short-term reversal with low-turnover signals creates a factor that:
1. **Enhances predictive power** (RankIC 0.05601 vs 0.02356)
2. **Reduces turnover** (11.27 vs 16.25)
3. **Generates positive after-fee returns** (0.0281 vs -0.0333)
4. **Maintains strong incremental value** after controlling for common factors

This provides a robust solution to the "high-turnover trap" where otherwise profitable signals are destroyed by trading costs.