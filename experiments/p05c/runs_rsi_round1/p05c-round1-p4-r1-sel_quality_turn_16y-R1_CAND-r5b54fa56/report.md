# Research Report — sel_quality_turn_16y (Tier 4)

## Question
Does adding PIT fundamental quality (2014–2025 `pub_date`-aligned `roe`, `gross_margin`, `cfo_per_share`) to `low_turn60` (direction **+1**) improve incremental predictability and TS-CSNet V2 net strategy IR/drawdown vs standalone `low_turn60` — or is quality redundant/dilutive?

## Factor (final, `/workspace/factor.py` = Variant A)
`F = z_cs(−turn60) + 0.5 · z_cs(quality)`, where `quality` = per-date cross-sectional robust mean (median/MAD z, clipped ±3, NaN-tolerant) of `roe`, `gross_margin`, `cfo_per_share`; masked to `in_csi500==1 & tradable==1`. All operations trailing-window or within-date; causality check **passed** (cut 2020-11-25, max_abs_diff 0.0).

## Evidence (signed receipts)

**Factor receipt exp-001** (`factor.py`, direction +1): days 2598, **mean RankIC 0.03971, Newey-West t(10) 5.4388, p≈0.00**, Q5−Q1 5d = +0.097%/day-equivalent (0.00097), biweekly rank autocorr 0.976, implied biweekly Top-50 ann. turnover 3.33.

**Incrementality (the core test)** — baseline rank corr with `low_turn60` = **0.861** (heavy overlap, as designed), yet after OLS-residualizing on the **full control set including low_turn60** (plus vol10, ret5, size, industry, beta60): **residual IC 0.01077, NW t = 3.694**. PIT quality carries statistically significant information orthogonal to low turnover → **not redundant**. (vs size/ind/beta only: resid IC 0.0345, t 9.91.)

**Sub-period stability**: early 2010–2016 IC 0.0405 (t 2.52), mid 2017–2021 IC 0.0420 (t 4.41), late 2022–2025 IC 0.0364 (t 2.62) — positive and stable in all three; annual IC positive 2015–2024, only 2025 negative (−0.005). Causal vol regimes: low-vol 0.0467 / high-vol 0.0320.

**Strategy head-to-head (TS-CSNet V2, biweekly Top-50, 2017–2025, real panel)**:

| Metric | Blend (bt-001) | low_turn60 control (bt-002) | Δ |
|---|---|---|---|
| 1x Ann_Excess | **+2.54%** | +2.24% | +0.30pp |
| 1x IR | **0.174** | 0.126 | +38% |
| 0x Ann_Excess | **+3.58%** | +3.02% | +0.56pp |
| 2x Ann_Excess / IR | **+1.51% / 0.075** | +1.47% / 0.055 | +0.04pp / +37% |
| Ann one-way turnover | 3.54 | 2.63 | +0.91 |
| ExPost Beta | 0.718 | 0.675 | +0.04 |

The blend beats standalone low_turn60 at **every fee level** (0x/1x/2x), so the quality tilt is not a gross-only artifact — it survives its own extra turnover. Best years: 2018 (+16.7% excess, IR 2.34), 2022 (+13.0%, IR 1.30); worst: 2025 (−15.2% excess) and 2024 (−1.5%). MaxDD per-year Rel_MaxDD worst −19.2% (2021); no portfolio-level MaxDD is exposed by the receipt (field null) — drawdown comparison rests on yearly Rel_MaxDD.


## Receipt metrics (verbatim keys, exp-001 / bt-001 / bt-002)

- `incremental_ols.resid_full_ctrl_lowturn_vol_ret5_size_ind_ic` = 0.01077, `resid_full_ctrl_nw_t10` = 3.694; `resid_size_ind_beta_ic` = 0.03451, `resid_size_ind_beta_nw_t10` = 9.91
- incremental_resid_t10 = 3.694 (incremental_resid_ic = 0.01077, full controls incl. low_turn60)
- subperiod_means: early_2010_2016 = 0.04054 (t 2.517), mid_2017_2021 = 0.04202 (t 4.408), late_2022_2025 = 0.03642 (t 2.619)
- `period_mean_rank_ic`: early_2010_2016 mean_ic=0.04054 nw_t10=2.517 (days 418); mid_2017_2021 mean_ic=0.04202 nw_t10=4.408 (days 1217); late_2022_2025 mean_ic=0.03642 nw_t10=2.619 (days 963)
- `baseline_rank_corrs.low_turn60` = 0.8614; `causal_regimes`: high_vol_ic 0.03198, low_vol_ic 0.04671
- bt-001 fee stress: `fee_1x.Ann_Excess` = 0.0254, `fee_1x.IR` = 0.174, `fee_0x_ann_excess` = 0.0358, `fee_2x_ann_excess` = 0.0151, `fee_2x_ir` = 0.0749, `Ann_OneWay_Turnover` = 3.5379, `ExPost_Beta` = 0.718
- bt-002 fee stress: `fee_1x.Ann_Excess` = 0.0224, `fee_1x.IR` = 0.1257, `fee_0x_ann_excess` = 0.0302, `fee_2x_ann_excess` = 0.0147, `fee_2x_ir` = 0.0545, `Ann_OneWay_Turnover` = 2.6298, `ExPost_Beta` = 0.6749

## Verdict

**Supports** (H1 and H2): quality is neither redundant nor dilutive — it adds orthogonal predictability (resid t 3.69 after low_turn60 control) and lifts net IR ~38% with small excess gains at all fee tiers. Effect is incremental-refinement sized, not transformative.

## Limitations (honest)
- Residual IC after full controls is 0.0108 — real but modest; most blend signal **is** the turnover signal (corr 0.86).
- 2025 annual IC negative and 2025 strategy excess −15.2%: the edge decayed in the most recent year; late-period factor t drops to 2.62.
- Higher turnover than standalone (3.54 vs 2.63) narrows the 2x-fee advantage to +0.04pp — cost sensitivity is real.
- Variant B (quality-gated conviction, `factor_B.py`) was designed but **not evaluated** — tool/time budget exhausted; no claim made for it.
- Historical exposed 2017–2025 panel, no market-impact modeling; KB prior that standalone PIT quality is weak alone (t≈1.01) is consistent with our finding that quality works as a **tilt on turnover**, not standalone.
