# Report: PIT Quality × Low-Turnover Complementarity (sel_quality_turn_16y, Tier 4)

**Assigned direction: +1** · Panel: real_16y CSI500, 2009-2025 (PIT fundamentals 2014-2025) · Target: 5-day open-to-open fwd return

## Hypothesis
Adding PIT fundamental quality — a pub_date-aligned composite of cross-sectional ranks of `roe`, `gross_margin`, `cfo_per_share` — to `low_turn60` (direction +1) improves (a) incremental RankIC after controls and (b) TS-CSNet V2 biweekly Top-50 net strategy IR/drawdown, versus standalone `low_turn60`; or alternatively PIT quality is redundant/dilutive.

## Factor implementations tested (all strictly causal: backward 60d rolling mean; per-date cross-sectional ranks only; masked to `in_csi500==1 & tradable==1`; no future shifts, no full-sample normalization)
- `quality`: mean of per-date pct-ranks of roe, gross_margin, cfo_per_share (NaN-safe average; NaN pre-2014)
- `lowturn`: −(60d mean of `turn`), pct-ranked
- `combo50` / `combo75`: 0.5/0.5 and 0.75/0.25 rank blends of lowturn and quality

## Evaluation receipts (signed, /evaluate.py, direction +1)

| Variant | days | Mean RankIC | NW t(10) | p | Resid IC (full ctrl incl. low_turn60) | Resid t |
|---|---|---|---|---|---|---|
| low_turn60 (E3, exp-003) | 3880 | **0.04237** | **7.68** | ~0 | — (is the control) | — |
| combo75 (E4, exp-004) **[final]** | 2598 | 0.04111 | 5.49 | ~0 | 0.00599 | 1.86 (n.s.) |
| combo50 (E1, exp-001) | 2598 | 0.03156 | 4.58 | ~0 | 0.00749 | 2.29 |
| quality (E2, exp-002) | 2598 | 0.0044 | 0.86 | 0.389 | 0.00729 | 2.22 |

Sub-period mean IC (early 2010-16 / mid 2017-21 / late 2022-25):
- low_turn60: 0.0391 / 0.0417 / **0.0490** — stable, strengthening late
- combo75: 0.0435 / 0.0399 / 0.0416 — stable but never above low_turn60 late
- quality: 0.0079 / 0.0147 / **−0.0101** — incremental value decays negative post-2021

Baseline correlations (combo75): low_turn60 0.951, vol10 −0.435, rolling_beta60 −0.492, log_float_mv 0.111, ret5 0.032, mom_230_20 −0.157. Causality prefix check passed (max_abs_diff 0.0) on all runs.

## Strategy head-to-head (TS-CSNet V2 biweekly Top-50, 2017-2025, signed backtest receipts)

| Metric | combo75 (bt-001) | low_turn60 (bt-002) |
|---|---|---|
| Ann_Excess (0x / 1x / 2x fee) | 2.73% / 1.80% / 0.88% | **3.02% / 2.24% / 1.47%** |
| IR (1x) | 0.096 | **0.126** |
| Ann one-way turnover | 3.18x | **2.63x** |
| Ex-post beta | 0.702 | 0.675 |

Standalone `low_turn60` dominates the quality blend at **every** fee level (0x/1x/2x) with **lower** turnover. Blending quality raised turnover (+0.55x/yr) and reduced net excess (−0.44% at 1x, −0.59% at 2x). Yearly attribution: the blend's only clear yearly win is 2017 (+1.8pp excess) and smaller 2020 drawdown (−15.7% vs −17.2% rel. MaxDD), but it loses in 2018, 2022, 2023, 2024 and crashes harder in 2025 (−24.2pp vs −16.1pp simple diff).

## Verdict: PIT quality is redundant/dilutive for low_turn60
1. **IC level**: quality standalone is insignificant (IC 0.0044, t=0.86, p=0.39). Its residual increment after controlling low_turn60 + vol + ret5 + size + industry + beta is only ~0.007 (t≈2.2) and turns negative in 2022-2025 (−0.0101, t=−1.39).
2. **Blend level**: any quality weight monotonically dilutes RankIC (0.0424 → 0.0411 at 25% → 0.0316 at 50%) and weakens NW t (7.68 → 5.49 → 4.58).
3. **Strategy level**: the blend is worse on Ann_Excess, IR, and turnover at all fee stresses; drawdown improvement is negligible and within single-year noise.
4. Quality is nearly orthogonal to low_turn60 (rank corr 0.058), so the dilution is not double-counting — the quality signal itself simply does not predict 5-day returns in this panel, consistent with the KB prior (fk-p04d-pit-quality-standalone, t≈1.01).

## Final deliverable
`factor.py` returns the **combo75** factor (0.75·rank(−turn60̄) + 0.25·rank(quality)) — the factor under investigation, retaining strong significant predictability (IC 0.04111, t=5.49) — while `claims.json` records the honest **`insufficient`** verdict for the complementarity hypothesis: the signed evidence does not support incremental value of PIT quality over standalone low_turn60. The best-evidenced standalone configuration in this study remains pure `low_turn60` (IC 0.04237, t=7.68; 1x-fee excess 2.24%, IR 0.126).

## Limitations
- PIT fundamentals exist only 2014-2025, so blend evaluations cover 2,598 days vs 3,880 for low_turn60; pre-2014 comparison impossible.
- 5-day horizon may be too short for fundamentals; quarterly-quality interactions at longer horizons were not testable with this harness label.
- Single composite form of quality (equal-weight rank mean); alternative constructions (industry-relative quality, quality×value interactions per KB fk p05b-s2-real_val_qual_cond_16y) were out of scope here.
- Backtest is historical/exposed (2017-2025), no market-impact modeling; 2025 was weak for all low-turnover variants (beta ~0.5 in a high-beta year).
- Verdict `insufficient`, not `opposes`: the quality increment is positive-but-insignificant (t≈2.2), not significantly opposite-sign.
