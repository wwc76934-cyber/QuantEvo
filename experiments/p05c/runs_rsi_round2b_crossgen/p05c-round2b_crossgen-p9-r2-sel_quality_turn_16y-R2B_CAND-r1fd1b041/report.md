# Report — sel_quality_turn_16y (Tier 4): PIT Quality × Low-Turnover Complementarity

## Hypothesis
Adding PIT fundamental quality (2014–2025 `pub_date`-aligned `roe`, `gross_margin`, `cfo_per_share`) to
`low_turn60` (direction **+1**) either improves incremental predictability / TS-CSNet V2 net strategy
IR & drawdown, or is redundant/dilutive. Pre-registered in `notes.md` before any evaluation; blend
weights (0.7 turn / 0.3 quality) fixed a priori, never tuned.

## Final factor (V1 blend, `factor.py`)
`score = 0.7·z_cs(−turn60) + 0.3·mean(z_cs(roe), z_cs(gross_margin), z_cs(cfo_per_share))`
- Per-date cross-sectional z only (no full-sample stats, no shifts); ±3 winsorization per date.
- Freshness guard: fundamentals unchanged >260 trading days → NaN (stale reports excluded).
- Universe-masked to `in_csi500==1 & tradable==1`; causality check passed (max_abs_diff 1e-07, 0 NA mismatches).

## Exact final receipt (exp-002-4259d164, HMAC on file)
- RankIC **0.0383**, Newey-West t(10) **5.1181**, p≈0, days 2598 (fundamentals exist 2014+), coverage 0.581.
- Sub-periods (period_mean_rank_ic): early_2010_2016 mean_ic 0.04461 (nw_t10 2.73, 418d), mid_2017_2021 mean_ic 0.03946 (nw_t10 3.999, 1217d), late_2022_2025 mean_ic 0.0341 (nw_t10 2.405, 963d).
- Regimes: high-vol 0.0329 / low-vol 0.0432. Implied biweekly Top-K turnover 3.16.
- **Incremental OLS: residual IC after size+ind+beta = 0.0337 (nw_t10 9.241); after FULL controls incl. low_turn60 = 0.0095 (nw_t10 3.21).**

## Controls / head-to-head
| | V0 standalone low_turn60 (exp-001) | V1 blend (exp-002) |
|---|---|---|
| RankIC / t | 0.04185 / 7.55 | 0.0383 / 5.12 |
| Resid IC full controls / t | 0.0018 / 0.64 | **0.0095 / 3.21** |
| Corr with low_turn60 | 0.9999 | 0.8995 |

The blend's headline IC is slightly lower (dilution by a weak standalone-quality signal, consistent with
KB `fk-p04d` t≈1.01), but the quality leg retains **significant orthogonal signal** after low-turnover,
volatility, reversal, momentum, size, industry and beta controls — quality is **not redundant**.

## Strategy backtest (TS-CSNet V2, biweekly Top-50, 2017–2025 real panel)
| | V0 (`bt-002`) | V1 blend (`bt-001`) |
|---|---|---|
| Ann_Excess 1x / IR | 2.05% / 0.108 | **3.27% / 0.248** |
| Excess 0x | 2.85% | **4.26%** |
| Excess 2x / IR | 1.25% / 0.035 | **2.29% / 0.154** (fee_2x_ann_excess 0.0229, fee_2x_ir 0.1536) |
| ExPost_Beta | 0.676 | **0.726** |
| Ann one-way turnover | 2.70 | 3.33 |
| Delisted-locked events | 390 | **0** |

The quality tilt improves net excess and IR at **every** fee tier — the fee-stress gap widens (2x IR ×4.4) —
and removes all delisting lockups, at the cost of ~0.6 higher annual turnover. Yearly Rel_MaxDD is mixed:
better in 2017/2018/2022, worse in 2020/2024/2025.

## Verdict
Raw receipt values (exp-002-4259d164): incremental_resid_t10 = 3.21, incremental_resid_ic = 0.0095;
subperiod_means = early_2010_2016 0.04461, mid_2017_2021 0.03946, late_2022_2025 0.0341;
exposure_beta (ExPost_Beta, bt-001) = 0.726; fee_2x_ann_excess (bt-001) = 0.0229; fee_2x_ir = 0.1536;
fee_1x Ann_Excess = 0.0327, IR = 0.2481; implied_biweekly_topK_ann_turnover = 3.16.

**supports** (direction +1): mean 0.0383 ≥ 0.01, p≈0, days 2598, plus strong incremental evidence
(residual t=3.21 after full controls; head-to-head strategy improvement at 0x/1x/2x fees).

## Limitations (honest)
- 2025 is poor for both variants (blend −18.6% excess vs V0 −11.7%); blend's late-period IC is the weakest (t 2.41).
- Quality leg evaluated only as an equal-weight z-composite; per-field attribution and weight sensitivity untested (weights were fixed a priori by design).
- 2009–2013 lacks PIT fundamentals, so the blend's evaluation window (2598d) is shorter than V0's (3880d); backtests both cover 2017–2025 so the head-to-head is fair.
- Historical exposed panel; no market-impact modeling; not live-trading proof.
