# Report: Amount / Trailing 12-Session Mean Amount (direction +1)

## Factor definition
`factor(t) = amount(t) / mean(amount(t-11..t))`, where the mean is the arithmetic mean over the trailing 12-session window including today. A full window is required: if fewer than 12 valid (non-NaN) observations fall in the window, the factor is NaN. No imputation; output is a dates x instruments float frame with the same axes as the input panel.

## Result (single evaluate.py run, horizon = 5)
- Days with valid IC: 467
- Mean daily RankIC: **-0.00661**
- Newey-West t (lag 10): **-0.7984**
- Two-sided p: **0.425**
- Annual mean IC: 2022 = -0.0084, 2023 = -0.0049 (consistently slightly negative, never positive)
- Coverage: 484 dates x 729 instruments, 232,160 valid cells, NaN rate 3.6%

## Verdict: insufficient
The evidence requirements for directional evidence were 100+ days, |mean| >= 0.01, and two-sided p <= 0.05. The result fails all three thresholds that matter here: |mean| = 0.00661 < 0.01 and p = 0.425 >> 0.05. Moreover, the point estimate is **negative**, i.e. opposite in sign to the assigned direction (+1: high traded value predicts higher future returns). We do not flip the direction after seeing results; the honest conclusion is that the data do not support the assigned hypothesis.

## Interpretation
- The 5-day quintile spread (Q5 - Q1) is essentially zero (1e-05), so there is no monotone return pattern across the factor even before sign considerations.
- The factor is perfectly correlated (rank corr 1.0) with a baseline `amount12` signal, i.e. this is the standard short-term "money flow / turnover spike" construction. The mild negative point estimate is consistent with the well-documented short-term reversal pattern: stocks with elevated recent traded value relative to their own norm tend to underperform slightly over the following days — but the effect here is statistically indistinguishable from zero.
- The signal is highly correlated with 5-day reversal (baseline ret5 rank corr 0.36), so any true effect would likely be entangled with reversal, not an independent "attention predicts continuation" effect.

## Why negative evidence may be valid here
- The test is pre-specified in direction (+1) and the evaluation pipeline is symmetric and mechanical: paired daily ranks, Newey-West standard errors, fixed horizon. A null or opposite-sign result from such a pipeline is informative — it is not a failed implementation, since the factor computes cleanly (97% coverage) with a plausible cross-sectional distribution (median 0.90, IQR 0.71-1.16).
- Failing to confirm a popular "high turnover -> higher returns" story is meaningful: in CSI500 members over 2022-2023, relative traded-value spikes carried no positive predictive content for 5-day returns. Given the near-zero spread and the sign pointing the other way, the burden of proof for a continuation story is not met.
- Limitations: single market and two-year window (2022-2023); horizon fixed at 5 days; the factor is a ratio and could interact with price level or liquidity regimes not modeled here; exploratory evidence only — no performance claims are made, and one specification was tested (trials = 1), so there is no multiple-testing inflation, but also no robustness across horizons or factor variants.
