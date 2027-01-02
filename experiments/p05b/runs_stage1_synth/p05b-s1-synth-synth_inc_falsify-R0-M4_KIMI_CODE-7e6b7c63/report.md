# Tier 2 Research Report: 20-Day Volume-Surge Factor

## Hypothesis

A 20-day volume-surge factor—recent volume elevated relative to a 60-day baseline—adds genuine incremental predictive power for 5-day open-to-open forward returns with a **positive** sign (direction +1), beyond standard 60-day low turnover (`low_turn60`) and 10-day volatility (`vol10`).

## Factor implementation

The final factor (`/workspace/factor.py`) computes, for each stock and date:

```
signal = log(1 + mean(volume, 20d) / mean(volume, 60d))
```

with daily 1%/99% cross-sectional winsorization and masking to the active CSI500 tradable universe. Only past volume observations are used; no future shifts or full-sample normalization are employed.

## Key empirical findings

### Raw signal evaluation

| Metric | Value |
|---|---|
| Receipt | `exp-003-a21678ce` |
| Mean RankIC | **-0.06252** |
| Newey-West t(10) | **-2.9662** |
| Two-sided p-value | **0.00301** |
| Days | **194** |
| Coverage ratio | 1.00 |
| Causality check | Passed |
| Implied biweekly Top-K turnover | 7.36x |

The raw signal is statistically significant but with the **opposite** sign to the pre-registered +1 hypothesis: higher recent volume predicts lower 5-day returns.

### Incremental / control diagnostics

| Control / residual variant | RankIC | NW t(10) |
|---|---|---|
| Raw signal | -0.06252 | -2.9662 |
| Residual vs size + industry + beta | -0.04481 | -2.444 |
| Residual vs full controls (`low_turn60`, `vol10`, `ret5`, size, industry, beta) | **-0.05531** | **-2.909** |

The negative sign persists after removing the influence of the two specified baseline controls and the full set of baseline factors, indicating that the 20-day volume surge does **not** add positive incremental alpha.

### Cross-sectionally residualized signal

A separate implementation (`factor_resid.py`) explicitly residualizes the raw volume surge against `vol10`, `low_turn60`, and `log_float_mv` each day via cross-sectional OLS. The result is even more strongly negative:

| Metric | Value |
|---|---|
| Mean RankIC | **-0.07068** |
| Newey-West t(10) | **-3.4633** |
| Two-sided p-value | **0.00053** |
| Full-control residual IC | -0.05739 |
| Full-control residual t(10) | -3.042 |

### Baseline rank correlations (raw factor)

| Baseline | Correlation with volume surge |
|---|---|
| `ret5` | -0.0668 |
| `vol10` | +0.0641 |
| `low_turn60` | +0.0641 |
| `mom_230_20` | +0.0393 |
| `log_float_mv` | -0.0225 |
| `rolling_beta60` | -0.0660 |

The positive correlation with `vol10` and `low_turn60` confirms that volume spikes coincide with higher short-term volatility and higher turnover, but the residualized evidence shows this is not a simple proxy story.

### Strategy backtest (raw factor, direction +1)

Receipt: `bt-002-a21678ce`

| Metric | 0x fee | 1x fee | 2x fee |
|---|---|---|---|
| Ann. Return | 2.97% | 1.09% | -0.76% |
| Benchmark Ann. Return | 19.27% | 19.27% | 19.27% |
| **Ann. Excess** | **-16.30%** | **-18.18%** | **-20.03%** |
| **IR** | **-2.746** | **-3.058** | **-3.363** |
| Max Drawdown | -12.44% | -12.63% | -12.82% |
| ExPost Beta | 0.893 | 0.893 | 0.894 |
| Ann. One-Way Turnover | 7.49x | 7.49x | 7.49x |

The long-high-volume-surge portfolio underperforms the benchmark by roughly 18% annualized with an IR near -3.0 and high turnover, corroborating the negative IC evidence.

### Sub-period stability

| Period | Raw IC | Residualized IC |
|---|---|---|
| First half (2021 H1) | -0.0518 | -0.0622 |
| Second half (2021 H2) | -0.0732 | -0.0792 |
| Full year 2021 | -0.0625 | -0.0707 |

The negative sign is stable across the two halves of the sample; it is slightly stronger in the second half.

### Causal volatility regimes

| Regime | Raw IC | Residualized IC |
|---|---|---|
| High volatility | -0.0789 | -0.0864 |
| Low volatility | -0.0219 | -0.0246 |

The volume-surge effect is more negative in high-volatility regimes, consistent with a short-term volume/price-reversal pattern rather than a positive momentum effect.

## Verdict

**`opposes`**

The 20-day volume-surge factor produces a statistically significant negative predictive relation for 5-day forward returns (`mean = -0.06252`, `t(10) = -2.9662`, `p = 0.003`), and the sign remains negative after cross-sectional residualization and after controlling for `low_turn60`, `vol10`, ret5, size, industry, and beta. The strategy backtest confirms economically meaningful underperformance in the hypothesized +1 direction. No post-hoc sign flips were applied.

## Limitations

- The analysis is on a single synthetic year (2021, 194 trading days after window burn-in); out-of-sample generalization is unknown.
- The synthetic panel has 60 stocks, so cross-sectional residualization is performed on a small sample each day.
- Turnover is high (~7.5x), making the signal costly even before considering the wrong-signed prediction.
- The volume series is not split-adjusted; using turnover amount or turnover rate yields conceptually similar surge measures but was not exhaustively tested.
