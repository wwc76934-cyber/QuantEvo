# Research Notes: 20-day Volume Surge Factor Investigation

## Research Question
Does a 20-day volume-surge factor add genuine incremental predictive power for 5-day forward returns (direction +1) beyond standard 60-day low turnover (`low_turn60`) and 10-day volatility (`vol10`)?

Assigned direction: +1 (positive relationship expected)

## Pre-registered Hypotheses

### Hypothesis 1: Raw Volume Surge
**Mechanism**: Stocks experiencing unusually high volume relative to recent history may signal increased attention or institutional activity, potentially leading to short-term price momentum.

**Implementation**: Compute 20-day average volume, compare current volume to this average, and normalize by volatility to control for scale effects.

**Expected sign**: Positive - higher volume surge predicts higher forward returns.

### Hypothesis 2: Volume Surge Residualized Against Controls
**Mechanism**: After controlling for baseline factors (low turnover, volatility, size, momentum), the residual volume surge may capture unique information about attention-driven price pressure.

**Implementation**: Compute cross-sectional OLS residuals of volume surge against `low_turn60`, `vol10`, `log_float_mv`, and `mom_230_20`.

**Expected sign**: Positive incremental predictive power.

## Experimental Log

### Iteration 1: Raw Volume Surge Factor
- Date: Initial evaluation
- Factor: Raw volume surge = volume / 20d_avg_volume
- Results:
  - Mean RankIC: -0.0186 (negative, opposite to hypothesized +1 direction)
  - NW t(10): -1.2934, p=0.19587 (not statistically significant)
  - Days: 194, coverage: 1.0
  - Baseline correlations:
    - vol10: 0.052 (positive correlation with volatility)
    - low_turn60: 0.1116 (positive correlation with low turnover)
    - mom_230_20: 0.0279 (positive correlation with momentum)
  - Incremental OLS residual IC: -0.01594 (still negative after controlling for low_turn60, vol10, ret5, size, industry)
  - Causal regimes: Both high-vol (-0.01403) and low-vol (-0.05224) periods show negative IC

**Interpretation**: Raw volume surge shows weak negative predictive power, opposite to hypothesized direction. Not statistically significant. Needs refinement.

### Iteration 2: Refined Volume Surge (Log + Volatility Normalization)
- Factor: log(volume / 20d_avg_volume) / vol10
- Results:
  - Mean RankIC: -0.01642 (still negative)
  - NW t(10): -1.1882, p=0.23476 (not significant)
  - Baseline correlations:
    - vol10: 0.0834 (positive correlation)
    - low_turn60: 0.112 (positive correlation)
    - mom_230_20: 0.0279 (positive correlation)
  - Incremental OLS residual IC: -0.01373 (still negative after full controls)
  - Causal regimes: High-vol (-0.00933), Low-vol (-0.0571) - stronger negative in low-vol periods

**Interpretation**: Normalizing by volatility didn't change the negative sign. The factor correlates positively with low turnover and volatility. Maybe volume surge captures attention for stocks that are already liquid/low-turnover, which might not lead to positive returns.

### Iteration 3: Volume Surge Residualized Against Low Turnover and Volatility
- Factor: Cross-sectional residuals of log(volume/20d_avg) after controlling for low_turn60 and vol10
- Results:
  - Mean RankIC: -0.02354 (more negative than previous versions)
  - NW t(10): -1.5747, p=0.11532 (closer to significance but still p > 0.05)
  - Baseline correlations:
    - vol10: -0.001 (successfully removed correlation with volatility)
    - low_turn60: 0.0368 (reduced from 0.112)
    - mom_230_20: 0.0093 (reduced from 0.0279)
  - Incremental OLS residual IC: -0.01446 (still negative after full controls)
  - Causal regimes: High-vol (-0.0196), Low-vol (-0.05023) - stronger negative in low-vol periods

**Interpretation**: Residualizing successfully removed correlations with controls, but the predictive power remains negative and not statistically significant. The negative sign is consistent across all versions.

### Iteration 4: Volume Surge Interacted with Momentum Sign
- Factor: (volume - 20d_avg)/20d_avg * sign(ret5)
- Results:
  - Mean RankIC: -0.00582 (weak negative)
  - NW t(10): -0.4268, p=0.66954 (not significant)
  - Baseline correlations: All negative but small
  - Incremental OLS residual IC: -0.00156 (very small)
  - Turnover: 18.57 (higher than previous versions)

**Interpretation**: Interacting volume surge with momentum sign didn't create positive predictive power. The factor remains weakly negative.

### Iteration 5: Z-score Normalized Volume Surge
- Factor: (volume - 20d_mean) / 20d_std
- Results:
  - Mean RankIC: -0.01901 (negative)
  - NW t(10): -1.353, p=0.17605 (not significant)
  - Baseline correlations:
    - vol10: 0.0561 (positive)
    - low_turn60: 0.1071 (positive)
  - Incremental OLS residual IC: -0.01357 (negative)
  - Causal regimes: High-vol (-0.01353), Low-vol (-0.0531) - stronger negative in low-vol periods

**Interpretation**: Z-score normalization doesn't change the negative pattern. All volume surge definitions show negative predictive power, opposite to hypothesized direction.

### Summary of Findings So Far:
1. All volume surge variants show negative RankIC (-0.0058 to -0.0235)
2. None are statistically significant at p < 0.05
3. The negative sign is consistent across different formulations
4. Volume surge correlates positively with low_turn60 and vol10
5. After residualizing against controls, predictive power remains negative

### Next Step: Backtest the strongest version
- Run backtest on residualized version (Iteration 3) which had strongest negative signal.