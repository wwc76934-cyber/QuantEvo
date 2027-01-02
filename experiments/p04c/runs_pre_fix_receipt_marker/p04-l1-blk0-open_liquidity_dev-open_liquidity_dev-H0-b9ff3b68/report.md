# Report: Liquidity Instability Factor (LI)

## Factor definition
- **Core signal**: trailing 21-day standard deviation of daily changes in log
  dollar volume (`amount`), per stock — a scale-free measure of how erratic the
  stock's trading liquidity flow is day to day.
- **Incrementalization**: each day the cross-sectional rank-z of the core signal
  is orthogonalized via OLS against rank-z of 5-day reversal and rank-z of
  21-day return volatility. Only the residual is traded, so any predictive
  power is *not* explainable by basic volatility/reversal.
- **Masking**: member (`in_csi500`) and `tradable` filters applied where usable;
  NaN for gaps/history warm-up; no imputation.

## Pre-registered hypothesis (notes.md, written before evaluation)
Higher liquidity instability predicts LOWER 5-day open-to-open returns
(direction -1). Falsifier: mean IC >= 0, or |mean| < 0.01 / p > 0.05, or the
sign not being negative in both calendar years. No post-hoc sign flips.

## Results (trusted CLI, exp-002)
| Metric | Value | Pre-registered criterion | Met |
|---|---|---|---|
| Days | 466 | >= 100 | yes |
| Mean daily RankIC | **-0.02211** | < 0 and \|mean\| >= 0.01 | yes |
| Newey-West t (lag 10) | -3.05 | two-sided p <= 0.05 (p = 0.0023) | yes |
| 2022 mean IC | -0.0316 | negative | yes |
| 2023 mean IC | -0.0128 | negative | yes |
| High-vol regime IC (229 d) | -0.0296 | negative | yes |
| Low-vol regime IC (229 d) | -0.0142 | negative | yes |
| Q5-Q1 5-day return spread | -0.00034 | negative (top instability underperforms) | yes |

**Verdict: supports** the assigned direction (-1).

## Incremental value
Baseline rank correlations of the final (residualized) signal: vol10 = 0.33,
ret5 = 0.089, amount12 = -0.049. Because the signal is explicitly residualized
against reversal and volatility each day, its significant negative IC
(-0.022, t = -3.05) represents predictive content *beyond* those baselines by
construction. The residual correlation with vol10 (0.33) shows the
orthogonalization removed much but not all volatility co-movement; the
remaining independent component still carries the signal.

## Extreme signals and economic narrative
The dominant quadrant for top-decile LI stocks is **price_up_vol_up** (34.2%),
with price_down_vol_down next (31.3%). This matches the pre-registered
narrative: erratic liquidity typically arises around buying-climax episodes
(price and volume spiking together, attention-driven churn), and the negative
Q5-Q1 spread (-3.4 bps per 5 days) shows these churny names subsequently
give back gains relative to stable-liquidity names.

## Stability
The negative sign holds in both calendar years and in both high- and
low-volatility regimes (stronger in high-vol: -0.0296 vs -0.0142), consistent
with instability mattering more when attention/speculation is elevated.

## Limitations
- Exploratory evidence only; no performance claims. RankIC magnitudes (~2%)
  are modest and transaction costs are not modeled.
- 2022–2023 CSI500-only panel; generalization to other markets/periods untested.
- The residualization controls only for reversal and volatility; other
  confounders (e.g., size, liquidity level itself) are not orthogonalized,
  though the near-zero amount12 correlation (-0.049) suggests level of
  liquidity is not driving the signal.
- Two evaluation runs occurred: the first (exp-001) returned zero coverage due
  to a masking bug (dtype/filter handling), fixed before any signal statistics
  were observed; no signal-informed changes were made afterward.

## Why negative evidence may be valid
A negative or null result here would still be informative: the falsifier was
fixed in advance, so an insignificant or wrong-signed IC would have genuinely
refuted the "churn precedes give-back" claim for this factor construction —
e.g., if liquidity instability merely repackaged volatility/reversal, the
residualized IC would have collapsed to ~0. Reporting such an outcome honestly
prevents publication-style sign-flipping and keeps the factor library free of
overfit signals. Valid negative results constrain future hypothesis space and
are archived with code hashes, making them reproducible checks rather than
wasted effort.
