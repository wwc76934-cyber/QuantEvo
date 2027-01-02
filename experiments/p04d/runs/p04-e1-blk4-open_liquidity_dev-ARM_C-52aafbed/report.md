# Report — LIQ-INST: daily liquidity-instability factor (CSI500 panel, 2022–2023)

## Hypothesis (pre-registered in notes.md before each evaluation)
Days of unstable trading liquidity (high day-to-day dispersion of turnover
over the trailing week) proxy for disagreement / uncertain price discovery.
Stocks whose liquidity is churning should underperform over the next week.
**Expected sign: negative RankIC (assigned direction -1).**
**Falsifier: significant opposite-sign IC (|mean| >= 0.01, p <= 0.05, positive).**

## Factor definitions
- **LIQ-INST v1** (primary, `factor.py`): rolling 5-day coefficient of
  variation of daily `amount` (std/mean), full window required, no
  imputation, NaN for inactive gaps.
- **LIQ-INST v2** (incremental test, run #2): cross-sectional OLS residual of
  v1 on same-day basic volatility (10d return std) and reversal (past 5d
  return), per date.

## Results (from /evaluate.py, horizon 5)

| Run | Factor | days | mean RankIC | NW t(10) | p | 2022 IC | 2023 IC | high-vol IC | low-vol IC |
|---|---|---|---|---|---|---|---|---|---|
| 1 | v1 (CV of amount) | 474 | **-0.0216** | -3.89 | 0.0001 | -0.0306 | -0.0126 | -0.0227 | -0.0198 |
| 2 | v2 (orthogonalized) | 468 | -0.00937 | -1.59 | 0.112 | -0.0198 | +0.0008 | -0.0131 | -0.0055 |

### Verdict (decision table, applied mechanically)
Run #1: days=474 >= 100, |mean|=0.0216 >= 0.01, p=0.0001 <= 0.05,
sign(mean) = -1 = direction → **supports**.

## Stability across regimes and years
- Both calendar years negative (2022: -0.031, 2023: -0.013); weaker in 2023
  but same sign throughout.
- Both volatility regimes negative and nearly identical (high-vol days
  -0.023 vs low-vol days -0.020), so the signal is not a high-volatility
  artifact.

## Incremental value vs basic volatility / reversal
- v1 correlates with the baselines (rank corr: vol10 +0.27, ret5 +0.19,
  amount12 +0.17): unstable-liquidity names are also volatile/reversing names.
- After orthogonalizing (v2), the IC keeps the expected negative sign but
  falls to -0.0094 (t=-1.59, p=0.11) — **not significant**. Honest reading:
  the raw instability signal is significant, but its *incremental* component
  beyond volatility and reversal is weak/insufficient in this sample.
  A precise null on the residual is absence of incremental evidence, not a
  sign flip; no post-hoc flips were made.

## Extreme signals and the economic narrative
Top-decile v1 observations are dominated by the *price-up / volume-up*
quadrant (54.3% of top-decile cells vs 17.0% price-down/vol-up): extreme
liquidity instability typically occurs when surging turnover accompanies
rising prices — attention-driven churn/disagreement. Consistent with the
narrative, those extreme-instability names underperform (quintile mean 5d
return Q5 -0.00183 vs Q1 -0.00161; Q5-Q1 spread -0.00022). In v2 the top
decile is more mixed (44.6% up/up, 22.7% down/vol-up) and the IC weakens,
consistent with part of the raw signal being price/volume co-movement that
volatility/reversal already capture.

## Why negative evidence may be valid
The v2 residual result (mean -0.0094, p=0.11) is a valid *insufficient*
outcome: with 468 days the design had power to detect effects of the size
seen in run #1, so a non-significant residual is genuine evidence that the
incremental information beyond vol/reversal is small — not a failed test.
Under the decision table, absence of support is never treated as
falsification; falsification would require a *significant opposite-sign*
result, which did not occur in either run.

## Limitations
- Exploratory, single market (CSI500 members), 2022–2023 only; no
  out-of-sample or transaction-cost analysis; no performance claims.
- RankIC is a cross-sectional association; the quintile spread is small
  (-0.00022 per 5 days), so economic magnitude is modest even where the IC
  is statistically significant.
- v2 uses a per-date OLS on ~700 names; residual noise reduces power
  (468 days, t=-1.59), so "insufficient" for v2 could reflect limited
  power rather than truly zero increment.
- trials=2 counts every archived /evaluate.py run (both runs archived;
  no errored runs).
