# Research Report — Turnover Acceleration in CSI500 (sel_turn_accel_falsify_16y, Tier 3)

## 1. Hypothesis (assigned, pre-registered)

**H1 (direction +1):** Short-term turnover acceleration
`ACC = MA5(turn) / MA20(turn)` positively predicts 5-day open-to-open forward
returns in CSI500 — i.e., rising turnover signals higher near-term returns.

Pre-registered falsification priors (from KB before any evaluation): the verified
`low_turn60` premium (IC ≈ +0.042, t ≈ 7.3) implies the *opposite* sign; prior
liquidity-instability legs decayed post-2021 and failed fee stress (fk-p05a/b).

## 2. Primary evaluation — raw ACC, direction +1 (signed receipt exp-001-3ae59e1e)

| Metric | Value |
|---|---|
| Days / coverage | 3880 / 0.9874 |
| Mean RankIC | **-0.01478** |
| Newey-West t(10) | **-4.4229** |
| p (two-sided) | **1e-05** |
| Q5−Q1 5-day return | 0.00008 (≈ 0) |
| Implied biweekly Top-K one-way turnover | 23.14x |
| Daily rank autocorr / biweekly | 0.919 / -0.064 |

`direction × mean = -0.01478 ≤ -0.01` with `p = 1e-05 ≤ 0.05` and days = 3880 ≥ 100 →
**statistically significant OPPOSITE-sign evidence.** Rising turnover predicts
*lower* 5-day returns, refuting H1 as stated.

**Sub-period stability (all negative, no regime where H1 holds):**
- 2010–2016: IC -0.01656 (t = -3.415, 1700 d)
- 2017–2021: IC -0.01375 (t = -2.306, 1217 d)
- 2022–2025: IC -0.01296 (t = -1.813, 963 d)

Annual ICs are negative in 12 of 16 years (only 2014/2017/2018/2023 marginally
positive, max +0.0135 in 2018). Causal volatility regimes: high-vol IC -0.02268,
low-vol IC -0.00825 — the anti-signal is stronger in high-volatility regimes.

## 3. Confounding analysis (receipt exp-001 + controlled eval exp-002-ac6f6f9a)

Baseline rank correlations of raw ACC: **ret5 +0.3273**, **vol10 +0.1879**,
low_turn60 +0.0809, mom_230_20 -0.0504, log_float_mv +0.0197, rolling_beta60 -0.0185.
ACC loads heavily on short-term reversal and volatility-burst exposure.

Host-side incremental OLS (exp-001): after size+industry+beta controls the residual
IC stays -0.01673 (t = -7.223); after **full controls (low_turn60, vol10, ret5,
size, industry, beta)** it shrinks to -0.00359 (t = -1.83).

Explicit controlled variant (exp-002-ac6f6f9a): ACC residualized daily
cross-sectionally against rank(ret5), rank(vol10), rank(low_turn60) — all strictly
causal, causality check passed (max_abs_diff 0.0):
- Mean RankIC **-0.00214**, NW t(10) **-0.8143**, p = 0.415 → **no significant
  signal in either direction**; sub-periods mixed and insignificant
  (+0.0035 / -0.0074 / -0.0054).
- Conclusion: the raw ACC's significant negative IC is **confound-driven**
  (short-term reversal + volatility + turnover level), not an independent
  acceleration mechanism. No residual positive alpha exists for direction +1.

## 4. Strategy backtest & turnover drag (signed receipt bt-001-3ae59e1e, direction +1)

TS-CSNet V2 biweekly Top-50, CSI500 2017–2025, factor_code_sha 3ae59e1e (same as exp-001):

| Fee layer | Ann_Excess | IR |
|---|---|---|
| 0x | **-5.98%** | — |
| 1x | **-11.58%** | -1.329 |
| 2x | **-16.67%** | -1.9622 |

- One-way turnover **21.21x/yr**; each 1x fee layer costs ≈ 5.3–5.7%/yr.
- ExPost_Beta **0.9411**; Max_Drawdown not reported; Sharpe (1x) -0.3997.
- Yearly excess negative in 7 of 9 years (worst -33.2% in 2019, -24.7% in 2020,
  -20.6% in 2024); only 2021 (+7.9%) and 2023 (+0.7%) positive.
- Even at **zero fees** the strategy loses 5.98%/yr — the failure is directional,
  not merely cost-driven; fees then roughly triple the loss.

## 5. Verdict

**`opposes`.** With direction fixed at +1 (never flipped), the signed evidence is
significant and negative: mean RankIC -0.01478, t(10) -4.42, p = 1e-05 over 3880
days, consistent across all three sub-periods. Rising 5d/20d turnover acceleration
predicts *lower* 5-day returns in CSI500 — the well-documented low-turnover/anti-
chasing premium, not a rising-turnover alpha. After removing ret5/vol10/low_turn60
confounds, no tradable signal remains (IC -0.0021, t -0.81), and the long-high-ACC
strategy is unprofitable even before fees (-5.98%/yr excess at 0x).

## 6. Limitations

- Historical CSI500 panel (2009–2025); not a live out-of-sample test.
- Backtest does not model market impact; 3 locked stocks use simplified delisting
  recovery (476 locked-sell events at 7.3% avg ratio).
- The controlled residualization is one parameterization (rank-OLS on 3 confounds);
  other control sets could shift the residual IC, but host-side full-control OLS
  (-0.00359, t -1.83) corroborates the null incremental result.
- Fundamentals fields unused; scope restricted to the assigned turnover mechanism.

## 7. Raw receipt values (verbatim, for verification)

- exp-001-3ae59e1e (final factor.py, sha 3ae59e1e7306c822): `mean_rank_ic: -0.01478`,
  `nw_t10: -4.4229`, `p_two_sided: 1e-05`, `days: 3880`,
  `period_mean_rank_ic: early_2010_2016 mean_ic -0.01656 (nw_t10 -3.415),
  mid_2017_2021 mean_ic -0.01375 (nw_t10 -2.306), late_2022_2025 mean_ic -0.01296
  (nw_t10 -1.813)`, `resid_size_ind_beta_ic: -0.01673`,
  `resid_size_ind_beta_nw_t10: -7.223`,
  `resid_full_ctrl_lowturn_vol_ret5_size_ind_ic: -0.00359`,
  `resid_full_ctrl_nw_t10: -1.83`,
  `implied_biweekly_topK_ann_turnover: 23.14`.
- bt-001-3ae59e1e (direction 1): `fee_0x_ann_excess: -0.0598`,
  `fee_1x.Ann_Excess: -0.1158`, `fee_1x.IR: -1.329`,
  `fee_2x_ann_excess: -0.1667`, `fee_2x_ir: -1.9622`,
  `Ann_OneWay_Turnover: 21.2132`, `ExPost_Beta: 0.9411`.
- exp-002-ac6f6f9a (controlled variant): `mean_rank_ic: -0.00214`,
  `nw_t10: -0.8143`, `p_two_sided: 0.41548`,
  `period_mean_rank_ic: early_2010_2016 mean_ic 0.0035 (nw_t10 0.941),
  mid_2017_2021 mean_ic -0.00739 (nw_t10 -1.542), late_2022_2025 mean_ic -0.00545
  (nw_t10 -0.984)`, `resid_size_ind_beta_ic: -0.00437`,
  `resid_size_ind_beta_nw_t10: -2.32`,
  `resid_full_ctrl_lowturn_vol_ret5_size_ind_ic: -0.00304`,
  `resid_full_ctrl_nw_t10: -1.563`,
  `implied_biweekly_topK_ann_turnover: 22.85`.

## 8. Artifacts

- `factor.py` — final factor (raw ACC), matches exp-001/bt-001 receipts (sha 3ae59e1e).
- `factor_controlled.py` — confound-check variant, matches exp-002 (sha ac6f6f9a).
- `claims.json` — verdict `opposes`, mean -0.01478, t10 -4.4229 (exp-001 receipt).
- `notes.md` — pre-registration and decision log.
