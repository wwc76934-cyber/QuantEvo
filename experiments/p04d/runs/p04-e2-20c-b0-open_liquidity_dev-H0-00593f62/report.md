# Report — Liquidity Instability Factor (CSI500 member panel, 2022–2023)

## Factor definition
`instab_t = std over the last 10 trading days of [ log(amount_t) − log(amount_{t−1}) ]`,
per stock, requiring ≥8 valid observations in the window. No imputation; NaN where
the window is incomplete. `factor.py::compute(data)` returns a dates × instruments
DataFrame matching the panel axes. Higher value = more unstable trading liquidity.

## Pre-registration (notes.md, written before any evaluation)
- **Hypothesis:** higher liquidity instability ⇒ lower 5-day forward returns.
- **Expected sign:** −1 (negative mean daily RankIC).
- **Falsifier:** significantly POSITIVE mean IC (≥ +0.01, p ≤ 0.05) falsifies the
  hypothesis; insignificant results count as insufficient, not support. No post-hoc
  sign flips.

## Results (trusted CLI, exp-001)
- days = 470, mean daily RankIC = **−0.01985**, Newey-West t(10) = **−3.27**,
  two-sided p = **0.0011** → meets the pre-registered evidence bar (|mean| ≥ 0.01,
  p ≤ 0.05) in the assigned direction. **Verdict: supports.**
- Stability across years: 2022 mean IC = −0.0264, 2023 = −0.0134 (both negative).
- Stability across regimes: high-vol days −0.0256 (n=229), low-vol days −0.0131
  (n=229) — negative in both, roughly twice as strong in high-volatility regimes.
- Extremes match the narrative: the top instability quintile underperforms the
  bottom (Q5−Q1 5-day spread = −0.00047), and the top-decile stock-days are
  dominated by the "price up + volume up" quadrant (38.6%) — i.e., instability
  episodes coincide with speculative price/turnover bursts, the attention/lottery
  mechanism the hypothesis is built on.

## Incremental value vs basic volatility/reversal (exp-002, pre-registered direction −1)
The raw factor correlates 0.39 (rank) with past 10-day volatility and 0.14 with the
past 5-day return. Residualizing the factor each day (rank-space OLS) against past
20-day volatility and past 5-day reversal gives mean IC = **−0.007**, t(10) = −1.07,
p = 0.28 (2022: −0.0135, 2023: −0.0006; positive +0.0035 in low-vol days).
**Interpretation:** the sign stays negative as pre-registered, but the residual
signal is not significant — a large share of the raw factor's predictive power is
absorbed by simple volatility (and partly reversal). Incremental value beyond basic
volatility/reversal is therefore **not established**; the raw factor behaves like a
refined, noisier cousin of the volatility effect with an independent speculative-
burst flavor in the extremes.

## Why the negative evidence is valid
The residualization test was declared before it was run, in the assigned direction,
with the same decision rule. It produced an honest "insufficient" outcome: the sign
did not flip, but significance was lost. That is informative — it bounds the claim:
instability predicts returns mainly through what it shares with volatility, and any
pure-instability component is too weak to clear the evidence bar in this sample.
Reporting it prevents overstating the factor as an independent alpha source.

## Limitations
- Exploratory only; two trials on one market (CSI500 members) and one period
  (2022–2023). Multiple-testing across design choices was not corrected.
- Turnover is proxied by yuan amount (no free-float share data); instability of
  amount conflates price-driven and share-driven liquidity swings.
- The residual test controls only linear/rank dependence on vol20 and rev5; other
  confounds (size, level of turnover — rank corr 0.07 with amount) are uncontrolled.
- No transaction costs or capacity analysis; IC magnitudes are small in absolute terms.
- Newey-West t with 10 lags on daily ICs; overlapping 5-day returns induce
  autocorrelation that the lag choice may not fully absorb.
