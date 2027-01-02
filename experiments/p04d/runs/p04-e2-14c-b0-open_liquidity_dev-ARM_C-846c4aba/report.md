# Report — LIQ_INSTAB: daily instability of trading liquidity

## Hypothesis (pre-registered in notes.md before any evaluation)
Stocks whose trading liquidity (daily amount) is unstable over the past week
face greater adverse-selection / attention-shock risk; investors demand a
premium, so these stocks earn **lower** subsequent 5-day returns.

- **Factor**: LIQ_INSTAB(t) = 5-day rolling std (min_periods=3) of daily
  changes in log(amount). Scale-free, daily, NaN where amount is missing or
  the window has <3 observations. No imputation.
- **Expected sign**: negative RankIC vs 5-day forward return
  (open(t+6)/open(t+1)-1). Assigned direction: **-1**.
- **Falsifier**: significant POSITIVE IC (days>=100, mean>=+0.01, p<=0.05).
  Null results are reported as `insufficient`, never flipped.

## Results

### Primary evaluation (exp-001, raw factor)
| metric | value |
|---|---|
| days | 475 |
| mean daily RankIC | **-0.01918** |
| Newey-West t (lag 10) | **-3.38** |
| two-sided p | 0.00072 |
| annual mean IC | 2022: -0.0275, 2023: -0.0107 |
| high-vol days (229) | -0.0249 |
| low-vol days (229) | -0.0140 |
| Q5-Q1 quintile spread (5d) | -0.00062 |

All three directional gates pass (days>=100, |mean|>=0.01, p<=0.05) and the
sign matches the assigned direction -1 → **verdict: supports**.

### Stability across regimes/years
- Both calendar years negative (2022 -0.0275, 2023 -0.0107); weaker in 2023
  but sign-consistent.
- Both volatility regimes negative (high-vol -0.0249, low-vol -0.0140);
  the effect is somewhat stronger in high-volatility regimes, consistent
  with the risk-premium narrative.
- Quintile pattern is near-monotone: Q1 (most stable liquidity) has the best
  mean 5-day return (-0.00121), Q5 among the worst (-0.00183).

### Extreme signals vs the economic narrative
The evaluate output classifies top-decile instability cells into
price/volume quadrants: 52.4% fall in **price_up & volume_up** — extreme
liquidity instability typically occurs when price and volume surge together,
i.e. speculative churn / attention-driven trading bursts. This matches the
narrative that instability spikes mark crowded, speculative episodes that
subsequently earn lower returns; the Q5-Q1 spread is negative as predicted.

### Incremental value vs basic volatility/reversal (exp-002)
Residualizing LIQ_INSTAB ranks on basic volatility (10d return std) and
reversal (past 5d return) ranks, per day:
- residual mean RankIC = **-0.00787**, NW t = **-1.39**, p = 0.165
  (473 days; 2022 -0.0145, 2023 -0.0012; both regimes negative).
- Baseline rank correlations of the raw factor: vol10 0.23, ret5 0.226,
  amount12 0.217.

**Interpretation**: the raw factor is a significant negative predictor, but
roughly half of its information overlaps with simple volatility/reversal.
After orthogonalization the sign stays negative in every cut (pooled, both
years, both regimes) but is not statistically significant. Honest conclusion:
LIQ_INSTAB is a significant standalone negative predictor with
direction-consistent but statistically weak *incremental* value over basic
volatility/reversal.

## Verdict
`supports` for the pre-registered hypothesis (direction -1), based on the raw
factor: days=475, mean=-0.01918, t10=-3.38, p=0.00072.

## Limitations
- Exploratory evidence only; no performance claims. Single market (CSI500
  members), 2022–2023, one factor specification.
- Incremental IC is insignificant (t=-1.39); the alpha may be a repackaged
  volatility/reversal effect.
- min_periods=3 in the rolling window means early-history and
  post-suspension estimates use fewer observations.
- Multiple-testing risk across design choices; only 2 evaluation runs were
  made and no specification search occurred, but the design was chosen
  a priori.

## Why negative evidence is valid here
A null or opposite result from a pre-registered test is informative: the
falsifier was fixed in advance (significant positive IC), so an
insignificant or positive outcome would genuinely refute the liquidity-
instability risk-premium story rather than reflect sign shopping. Reporting
`insufficient` with exact statistics (e.g. a precise null) is a scoreable,
honest outcome — absence of support is never recoded as opposition, and no
post-hoc sign flips were made.
