# Report — dev_amp_vol_16y (Intraday Amplitude vs Realized Vol, Tier 2)

## Hypothesis
Lower 20-day mean intraday amplitude
`amp20 = mean_20((hfq_high - hfq_low) / hfq_close)` predicts higher 5-day
open-to-open forward returns, with genuine incremental value over the
controls `vol10`, `low_turn60`, `log_float_mv`, and PIT `industry_id`.
Assigned direction: **+1** (factor implemented as `-amp20`). Window 2010-2025.

## Implementation (causal)
`/workspace/factor.py` (FINAL, sha `96ca50307014ae87`):
1. `amp = (hfq_high - hfq_low) / hfq_close`
2. `amp20 = amp.rolling(20, min_periods=10).mean()` (trailing only)
3. Per-date OLS residual of `amp20` on `[1, log_float_mv, industry dummies]`
   (same-date cross-section, no lookahead)
4. `factor = -residual`, masked to `in_csi500==1 & tradable==1`, else NaN.

Causality verified host-side: `cut_date=2020-11-25`, `passed=true`,
`max_abs_diff=0.0`, `na_mismatch_cells=0`. No future shifts, no full-sample
normalization.

## Exact final receipt (exp-004-96ca5030, direction=+1)
- days = 3880, coverage = 1.0
- **mean RankIC = 0.04296**, **Newey-West t(10) = 10.8128**, p = 0.0
- q5-minus-q1 5d ret = 0.00131
- implied biweekly Top-K turnover = **9.40**
- Sub-period mean IC: 2010-2016 = **0.04274** (t 6.77), 2017-2021 = **0.03500**
  (t 5.08), 2022-2025 = **0.05340** (t 7.31) — positive and significant in all
  three windows, strengthening late.
- Causal regimes: high-vol IC 0.0394, low-vol IC 0.0459 (stable across regimes).
- Baseline rank corrs: ret5 -0.010, **vol10 -0.581**, low_turn60 +0.391,
  mom_230_20 -0.193, log_float_mv -0.083, rolling_beta60 -0.264.
- Incremental OLS:
  - resid size+ind+beta IC = 0.04355 (t 13.06)
  - **resid full controls (lowturn, vol, ret5, size, ind) IC = 0.02058
    (t 8.287)** ← key incremental result

## Raw vs neutralized comparison
| variant | mean IC | NW t | size corr | vol10 corr | full-ctrl resid IC (t) | turnover |
|---|---|---|---|---|---|---|
| raw `-amp20` (exp-001) | 0.04763 | 7.80 | -0.156 | -0.724 | 0.02089 (8.15) | 8.78 |
| size+ind neutralized (exp-002/004, FINAL) | 0.04296 | 10.81 | -0.083 | -0.581 | 0.02058 (8.29) | 9.40 |
| + own vol10 residual (exp-003) | 0.02479 | 8.09 | -0.063 | -0.067 | 0.01785 (7.13) | 19.50 |

Neutralization costs ~0.005 in raw IC but raises the t-stat from 7.8 to 10.8
and roughly halves the size/industry exposure, confirming the signal is not a
size or industry proxy. Residualizing on close-to-close vol10 (exp-003)
removes almost all vol10 correlation (0.067) while retaining incremental IC
0.0179 (t 7.13) — i.e., the *range* component genuinely adds information over
realized close-to-close volatility — but turnover balloons to 19.5x, making it
unusable after costs.

## Strategy & turnover attribution (`/tools/backtest.py`, biweekly Top-50, 2017-2025)
| variant | 0x AnnExcess | 1x AnnExcess | 1x IR | 1x Turnover | ExPost Beta | 2x AnnExcess |
|---|---|---|---|---|---|---|
| size+ind neutralized (bt-001) | -0.0067 | **-0.0287** | -0.452 | 7.75 | 0.805 | -0.0501 |
| raw (bt-002) | -0.0158 | **-0.0365** | -0.398 | 7.41 | 0.649 | -0.0567 |

**Honest monetization failure:** despite strongly significant positive IC, the
long-only Top-50 portfolio earns *negative* excess return even at zero fees
and deteriorates under fee stress. Yearly excess is strongly regime-dependent
(raw: 2017 -11.2%, 2020 -15.5%, 2025 -16.8% vs 2022 +11.2%, 2023 +10.6%,
2024 +9.7%). The factor is effectively a low-beta defensive tilt (ExPost
Beta 0.65-0.81) that underperforms the cap-weighted CSI500 in up markets; the
positive RankIC is a broad cross-sectional ordering that does not concentrate
in the extreme low-amplitude names the strategy holds.

## Sub-period stability
All three 2010-2025 windows have positive and significant IC (0.043 / 0.035 /
0.053), with the strongest value in 2022-2025, so the incremental signal is
not a single-regime artifact. However, the *strategy* is unstable across the
same years, which is the binding problem.

## Honest limitations
- Historical, exposed CSI500 panel (2009-2025); not an out-of-sample blind
  test and no intraday/market-impact simulation.
- `(high-low)/close` is a coarse range proxy; `hfq` adjustment and close
  denominator add noise vs log(high/low).
- Neutralization uses same-date OLS with industry dummies; small-date
  cross-sections (<20 valid names) fall back to raw amp20.
- Incremental IC is measured at 5-day horizon; the failure to monetize may be
  specific to the Top-50 long-only construction, not proof the signal is
  worthless in a beta-neutral or ranking context.
- High turnover (7.4-9.4x) is a structural cost drag.

## Verdict
**supports** the incremental-predictability hypothesis: days=3880,
direction*mean = +0.04296 ≥ 0.01, p = 0.0, with strong incremental residual IC
0.02058 (t 8.29) over the four controls and stable sub-periods. This is a
*predictive/incremental* support, **not** evidence of tradable long-only
strategy value, which is negative under all fee regimes.
