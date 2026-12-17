# dev_amp_vol_16y — Intraday Amplitude vs Realized Vol (Tier 2)

Assigned direction: **+1**. Budget: 22 model requests. Window 2010-2025.

## Pre-registration (before any evaluation)

Hypothesis H1 (raw): Lower 20-day mean intraday amplitude
`amp20 = mean_{20}((hfq_high - hfq_low)/hfq_close)` predicts higher 5-day
open-to-open forward returns. Implemented factor = `-amp20` so direction=+1.

Rationale: high-low range is a range-based (Parkinson-type) volatility
estimator using intraday information; the incremental question is whether it
adds predictive content beyond close-to-close `vol10`, `low_turn60`,
`log_float_mv`, and PIT `industry_id`.

H2 (industry/size-neutralized): Per-date OLS residual of amp20 on
`[1, log_float_mv, industry dummies]`, negated. Tests whether the signal
survives removal of size/industry structure.

H3 (vol10-residualized, exploratory): Per-date OLS residual of amp20 on
`[1, log_float_mv, own causal vol10, industry dummies]`, negated. Isolates the
range-over-close-vol component specifically.

Falsification: incremental OLS residual IC over the four controls is ~0 or
sub-period IC decays to zero.

Decision rule (pre-registered): supports iff days>=100, direction*mean>=0.01,
p<=0.05 (or strong incremental evidence consistent with H1); opposes iff
significant opposite sign; else insufficient.

Causal discipline: all factors use trailing rolling windows (min_periods set)
and same-date cross-sections only. No `shift(-k)`, no full-sample stats.
Inactive cells (`in_csi500!=1 | tradable!=1`) → NaN. All runs passed the
host physical prefix causality check (`max_abs_diff=0.0`, `na_mismatch=0`).

## Experiment log (signed receipts)

| exp | code sha | variant | mean RankIC | NW t(10) | p | subperiod IC (10-16 / 17-21 / 22-25) | resid full-ctrl IC (t) | implied turn |
|-----|----------|---------|-------------|----------|---|--------------------------------------|------------------------|--------------|
| exp-001 | b90a5ef7 | raw -amp20 | 0.04763 | 7.80 | 0.000 | 0.0418 / 0.0406 / 0.0667 | 0.02089 (8.15) | 8.78 |
| exp-002 | 96ca5030 | -amp20 resid size+ind | 0.04296 | 10.81 | 0.000 | 0.0427 / 0.0350 / 0.0534 | 0.02058 (8.29) | 9.40 |
| exp-003 | 99f3ffdf | -amp20 resid size+ind+vol10 | 0.02479 | 8.09 | 0.000 | 0.0310 / 0.0132 / 0.0286 | 0.01785 (7.13) | 19.50 |
| exp-004 | 96ca5030 | FINAL = exp-002 code re-run | 0.04296 | 10.8128 | 0.000 | 0.0427 / 0.0350 / 0.0534 | 0.02058 (8.287) | 9.40 |

Baseline rank correlations (FINAL exp-004): ret5 -0.010, vol10 -0.581,
low_turn60 +0.391, mom_230_20 -0.193, log_float_mv -0.083, rolling_beta60 -0.264.

## Strategy backtests (TS-CSNet V2, biweekly Top-50, 2017-2025)

| bt | code sha | variant | 0x AnnExcess | 1x AnnExcess | 1x IR | Turnover | ExPost Beta | 2x AnnExcess |
|----|----------|---------|--------------|--------------|-------|----------|-------------|--------------|
| bt-001 | 96ca5030 | size+ind neutralized | -0.0067 | -0.0287 | -0.452 | 7.75 | 0.805 | -0.0501 |
| bt-002 | 761cd393 | raw -amp20 | -0.0158 | -0.0365 | -0.398 | 7.41 | 0.649 | -0.0567 |

## Decision rationale

- Raw and industry/size-neutralized both show strong positive full-sample IC
  and positive, stable sub-period IC (all three windows significant).
- Incremental OLS residual IC over [vol10, low_turn60, ret5, size, industry,
  beta] is 0.02058 (t=8.29) for the neutralized factor — genuine incremental
  predictability, not merely a size/industry proxy.
- The neutralized factor has a higher NW t (10.81 vs 7.80), lower size
  correlation (-0.083 vs -0.156) and lower vol10 correlation (-0.581 vs
  -0.724) than raw → chosen as FINAL.
- exp-003 confirms the range-over-close-vol component is real (vol10 corr
  -0.067, resid full-ctrl IC 0.0179, t=7.13) but its turnover explodes to
  19.5x; not selected.
- CRITICAL: despite strong IC, the tradable long-only Top-50 strategy is
  negative under all fee regimes (1x -2.9% to -3.7% AnnExcess, IR ~-0.4).
  The signal is a broad cross-sectional tilt that does not concentrate in the
  extreme low-amplitude tail and carries a low-beta defensive bias (ExPost
  Beta 0.65-0.81). This is an honest monetization failure.
- Verdict per pre-registered contract: the *incremental predictability*
  hypothesis is supported (mean 0.04296, p=0.0, strong incremental t). The
  strategy-level value is not established.
