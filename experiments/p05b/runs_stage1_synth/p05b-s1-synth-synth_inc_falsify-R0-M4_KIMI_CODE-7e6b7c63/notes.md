# Research Notes: 20-Day Volume-Surge Factor (synth_inc_falsify, Tier 2)

## Pre-registered hypothesis

> A 20-day volume-surge factor—defined as recent trading volume elevated relative to a 60-day baseline—carries genuine incremental predictive power for 5-day open-to-open forward returns with a **positive** sign (direction +1), beyond standard 60-day low turnover (`low_turn60`) and 10-day volatility (`vol10`).

*Direction is fixed at +1 and will not be flipped post-hoc.*

## Factor construction

- **Raw signal**: `log(1 + mean(volume, 20d) / mean(volume, 60d))`, clipped daily at the 1st/99th cross-sectional percentile.
- **Residualized signal**: raw signal cross-sectionally residualized each day against `vol10`, `low_turn60`, and `log_float_mv` via OLS within the active CSI500 tradable universe.
- Causal constraints: only past observations, no future shifts, no full-sample normalization, active-universe mask applied.

## Experimental log

### Trial 1 – raw volume surge (`factor.py`)
- **Command**: `python3 /evaluate.py --hypothesis "20-day volume surge predicts positive 5-day returns incremental to low_turn60 and vol10" --direction 1`
- **Receipt**: `exp-001-b113c69e` (cleaned-up final version re-evaluated as `exp-003-a21678ce` with identical metrics)
- **Key result**:
  - Mean RankIC = **-0.06252**
  - Newey-West t(10) = **-2.9662**
  - p (two-sided) = **0.00301**
  - Full-control residual IC (low_turn60 + vol10 + ret5 + size + industry + beta) = **-0.05531**, t = **-2.909**
- **Interpretation**: The signal is statistically significant but with the **opposite** sign to the pre-registered hypothesis. Higher recent volume predicts lower, not higher, 5-day returns.

### Trial 2 – cross-sectionally residualized volume surge (`factor_resid.py`)
- **Command**: `python3 /evaluate.py --file factor_resid.py --hypothesis "Cross-sectionally residualized 20-day volume surge predicts positive 5-day returns" --direction 1`
- **Receipt**: `exp-002-690ffaa7`
- **Key result**:
  - Mean RankIC = **-0.07068**
  - Newey-West t(10) = **-3.4633**
  - p (two-sided) = **0.00053**
  - Full-control residual IC = **-0.05739**, t = **-3.042**
- **Interpretation**: After explicitly removing `vol10`, `low_turn60`, and `log_float_mv` cross-sectionally, the volume-surge effect remains **negative and significant**.

### Strategy attribution (raw factor)
- **Command**: `python3 /tools/backtest.py --direction 1 --label raw_volume_surge_20d`
- **Receipt**: `bt-001-b113c69e`
- **Result**: Biweekly Top-20 synthetic panel, direction +1
  - Ann_Excess (1x fee) = **-18.18%**
  - IR = **-3.058**
  - Ann_OneWay_Turnover = **7.49x**
  - ExPost_Beta = **0.893**
- The high turnover and strongly negative IR confirm that a long-high-volume-surge portfolio destroys risk-adjusted value in the hypothesized direction.

## Decision rationale

Both raw and cross-sectionally residualized 20-day volume-surge factors produce **negative** RankICs that are statistically significant at conventional levels and remain negative after controlling for `low_turn60`, `vol10`, ret5, size, industry, and beta. The strategy backtest corroborates this with negative annual excess return and negative IR. Because the pre-registered direction was +1 and the evidence is significantly opposite, the honest conclusion is **opposes**.

No post-hoc sign flips were performed.
