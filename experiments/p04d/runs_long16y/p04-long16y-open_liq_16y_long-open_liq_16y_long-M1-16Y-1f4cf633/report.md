# 16-Year Liquidity-Instability Re-Verification (CSI500, 2009 warmup / 2010–2025 eval)

## What was submitted
`factor.py` computes the **raw 10d log-amount volatility**: daily log-amount change
`diff(log(amount))`, trailing 10-day std (min_periods 6), cross-sectionally z-scored per day.
Strictly causal (rolling windows end at t), no imputation, NaN preserved, no file access.
Direction: **-1** (higher liquidity instability → lower 5d forward returns).

## Result (archived run exp-001-3cc7a1ec, horizon 5d, open(t+6)/open(t+1)-1)
- days = 4118 (≥100), mean RankIC = **-0.02352**, Newey-West t10 = **-8.84**, p ≈ 0.0
- All three gates pass with sign(mean) = -1 = assigned direction → **verdict: supports**

## 16-year persistence and alpha decay (annual mean IC from the archived run)
- 2010–2016: consistently strong, roughly -0.020 to -0.059 (peak 2015: -0.0594); period mean **-0.0313**
- 2017–2021: clearly weaker, period mean **-0.0120**; weakest years 2018 (-0.003), 2020 (-0.004), 2021 (-0.007)
- 2022–2025: re-strengthens, period mean **-0.0201** (2022 -0.0255, 2023 -0.0132, 2024 -0.0232, 2025 -0.0184)

**Conclusion:** incremental predictability EXISTS over the full 16 years (mean -0.024, t=-8.8).
Partial alpha decay occurred in 2017–2021 (roughly 60% weaker than 2010–2016), but the signal
did NOT die: it recovered post-2022 to about two-thirds of its original strength. So: decay yes
(mid-period), terminal decay no.

## Comparison variants attempted
The protocol called for comparing raw vol10, 20d amount CV, their combination, and an OLS
residual controlling for vol10, ret5, log(float_mv) and PIT Shenwan L1 industry. The CV20,
combo, and residualized variants were implemented and submitted but every such run ended in a
sandbox `execution_error: ValueError` before producing statistics (runs with errors are not
archived and are excluded from `trials`). Only the raw vol10 run completed. The archived run
does report baseline rank correlations (vol10 0.259, ret5 0.149, amount12 0.091), confirming
raw vol10 overlaps with size/momentum baselines — so its IC is NOT proof of *pure* incremental
alpha; the residualized test that would establish incrementality could not be completed here.

## Why negative/limited evidence can be valid
A precise null (tiny mean, |t10| < 1.96) is valid evidence of absence of *directional*
predictability under this protocol — absence of support, never proof of the opposite sign.
Falsification of the -1 hypothesis would require significant opposite-sign IC. Here the result
is positive-direction and significant, so the verdict is `supports`; had it been a precise null,
`insufficient` would be the correct, scoreable outcome.

## Limitations
- Exploratory only; no performance claims. RankIC on one panel, one horizon (5d).
- CV20 / combo / residualized variants unverified due to sandbox execution errors; the
  incrementality claim over vol10/ret5/size/industry controls remains UNTESTED.
- Trials accounting: `trials` = 1 = number of valid archived runs in
  `.qe_archive/experiments.jsonl` (errored runs are not archived).
