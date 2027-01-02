# Report: Amount / Trailing 12-Session Mean Amount

## Factor definition
`factor_t = amount_t / mean(amount_{t-11..t})` — today's traded value divided by its trailing 12-session arithmetic mean including today. A full window of 12 valid (non-NaN) observations is required; otherwise the output is NaN. No imputation; inactive observations stay NaN as supplied by the panel.

## Hypothesis (assigned direction +1)
High traded value (relative turnover spike) predicts HIGHER future returns.

## Result (CSI500 member-only panel, 2022–2023, horizon 5, open(t+6)/open(t+1)-1)
- Days with valid IC: 467 (>= 100 required)
- Mean daily RankIC: **-0.00661**
- Newey-West t (lag 10): **-0.798**
- Two-sided normal p: **0.998**

## Verdict: insufficient
The evidence thresholds (|mean| >= 0.01 and p <= 0.05) are not met. The point estimate is negative (-0.0066), i.e. it points *opposite* to the assigned direction, but with t10 = -0.80 it is statistically indistinguishable from zero. We do not flip the direction after seeing results; we simply record insufficient evidence for the hypothesized positive relationship.

## Why negative evidence may be valid
A well-powered null result is informative: with 467 daily observations, any true mean RankIC of magnitude >= ~0.01 in either direction would likely have produced |t| > 2. The observed effect is both economically tiny and statistically insignificant, so the data do not support "high traded value predicts higher returns" on this panel. If anything, the (insignificant) negative sign is consistent with the widely documented turnover-shock pattern where volume/amount spikes coincide with short-term reversal — but that claim would require its own pre-registered test with direction -1, not a post-hoc flip here.

## Limitations
- Single market (CSI500 members), single regime (2022–2023); results may not generalize.
- Horizon fixed at 5 sessions with open-to-open returns; other horizons untested.
- RankIC with paired daily ranks is noisy at the daily level; Newey-West lag 10 may not capture all dependence.
- Exploratory evidence only; no performance claims are made.
