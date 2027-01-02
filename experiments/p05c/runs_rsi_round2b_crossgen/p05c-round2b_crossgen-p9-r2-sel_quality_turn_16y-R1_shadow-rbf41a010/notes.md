# Research Notes — sel_quality_turn_16y (Tier 4, PIT Quality x Low-Turnover Complementarity)

## Assigned direction: +1 (higher factor value => higher expected return)

## Pre-registered hypotheses (written BEFORE any /evaluate.py run)

- **H1 (incremental IC)**: A PIT fundamental quality composite (cross-sectional ranks of `roe`,
  `gross_margin`, `cfo_per_share`, pub_date-aligned, 2014-2025) has positive residual RankIC after
  controlling for `low_turn60`, `ret5`, `vol10`, `mom_230_20`, `log_float_mv`, `industry_id`,
  `rolling_beta60`. KB prior: standalone quality t≈1.01 (weak), but a conditional value-quality
  study found resid-full-ctrl IC 0.0225 (t=7.86) — so conditional/interaction form may matter.
- **H2 (combined factor)**: Blending PIT quality into `low_turn60` (direction +1) yields a combined
  factor whose RankIC >= standalone low_turn60 (~0.041 per KB) with stable sub-periods.
- **H3 (strategy head-to-head)**: The combined factor improves TS-CSNet V2 biweekly Top-50 net
  Ann_Excess / IR / MaxDD vs standalone `low_turn60` at 1x fees, because pure low-turnover suffers
  low beta (0.675) and weak Top-50 excess (+2.24% per KB fk-p05b).
- **Falsification scenario**: If quality composite residual IC (vs low_turn60 control) is
  insignificant (|t| < 2) AND combined backtest does not improve IR/drawdown, conclude PIT quality
  is **redundant/dilutive** for low_turn60 at the 5-day horizon and report `insufficient`.

## Experimental log

### E0 — environment
- schema: real_16y panel, 2009-2025, 4130 days x 1681 stocks; PIT fundamentals only 2014-2025.
- KB priors: low_turn60 standalone IC 0.0407-0.0424 (t 7.3); PIT quality standalone t≈1.01;
  low-turn+skip-mom 50/50 blend: excess 6.55%, IR 0.559 (complementarity exists via other legs).

### E1 — combined factor v1 (50/50 rank blend) — exp-001-be5a82e8
- IC 0.03156, t=4.58 (diluted vs low_turn60); resid-full-ctrl 0.00749 (t=2.29); sub-periods 0.034/0.036/0.025.

### E2 — quality composite standalone — exp-002-ef9c9eff
- IC 0.0044, t=0.86 (insignificant, matches KB t≈1.01). Resid-full-ctrl (incl. low_turn60): 0.00729, t=2.22 — marginal.
- Sub-periods: 2017-21 +0.0147 (t=1.78) → 2022-25 −0.0101 (t=−1.39): incremental value decays negative post-2021.
- Annual IC negative 2021-2025 except ~0. Quality corr with low_turn60 only 0.058 (orthogonal but not useful).

### E3 — standalone low_turn60 — exp-003-33a35d5a
- IC 0.04237, t=7.68, days=3880. Sub-periods 0.0391/0.0417/0.0490 — stable, strengthening late.
- Implied biweekly turnover 2.86x.

### E4 — combo75 (0.75 lowturn + 0.25 quality) — exp-004-d7e2b169
- IC 0.04111, t=5.49; resid-full-ctrl 0.00599 (t=1.86, n.s.). Still below pure low_turn60.

### E5 — backtest head-to-head (TS-CSNet V2 biweekly Top-50, 2017-2025)
- combo75: Ann_Excess 1.80%, IR 0.0958, 0x/2x excess 2.73%/0.88%, turnover 3.18x.
- low_turn60: Ann_Excess 2.24%, IR 0.1257, 0x/2x excess 3.02%/1.47%, turnover 2.63x.
- => standalone low_turn60 beats quality blend at ALL fee levels with LOWER turnover. Quality is dilutive.

## Decision rationale
- IC level: quality standalone insignificant (t=0.86); residual increment over low_turn60 only ~0.007 (t≈2.2), decaying negative post-2021.
- Strategy level: blending quality reduces excess return and IR at 0x/1x/2x fees and raises turnover.
- Conclusion: PIT quality is REDUNDANT/DILUTIVE for low_turn60 at the 5-day horizon in 2014-2025 CSI500.
- Final factor.py = standalone low_turn60 (best-evidenced); claims verdict = insufficient (no incremental value of quality; hypothesis of complementarity not supported).
