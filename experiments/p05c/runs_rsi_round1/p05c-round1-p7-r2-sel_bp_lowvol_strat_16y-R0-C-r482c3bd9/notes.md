# Research Notes — sel_bp_lowvol_strat_16y (Tier 4, Value + Low-Volatility Attribution)

## Pre-registered hypotheses (written BEFORE any /evaluate.py run)
Assigned direction: **+1** (higher factor score => higher expected 5-day forward return).

- **H1 (standalone value leg)**: Cross-sectional book-to-price `BP = 1/pb_mrq` (pb<=0 -> NaN guard) has positive mean RankIC on the CSI500 active universe at the 5-day horizon. Expectation: modest (0.01–0.03), weaker than low-turnover-type signals.
- **H2 (standalone low-vol leg)**: `LV60 = -std(daily hfq_close returns, 60d, min_periods=45)` has positive mean RankIC, expected ~0.03–0.05 by analogy with verified `low_turn60` (KB: IC 0.041–0.044, NW t≈7.3).
- **H3 (composite head-to-head)**: Equal-weight cross-sectional rank composite `0.5*rank(BP) + 0.5*rank(LV60)` achieves (a) mean RankIC >= max(standalone legs), (b) positive incremental OLS residual IC after size/industry/beta controls, and (c) superior net biweekly Top-50 TS-CSNet V2 performance (Ann_Excess at 1x and 2x fees) vs each standalone leg, because the value leg raises ExPost_Beta (pure low-vol suffers beta ~0.67–0.75 per KB) while keeping turnover low.
- **Falsification criteria**: If composite IC < best standalone IC AND composite net excess (1x) <= best standalone, H3 is rejected; verdict falls back to the best standalone leg or `insufficient`.

## KB context consulted (prior evidence)
- `low_turn60` standalone: IC 0.0407–0.0445, NW t 7.29–7.31; residual IC after size/ind/beta 0.0427 (t 12.76) but after full controls (incl. vol10, ret5) only 0.0037 (t 1.88) → low-vol family's *incremental* value over short-reversal/vol controls is thin.
- Pure low turnover strategy: low ExPost_Beta (0.675–0.744), weak Top-50 excess (+2.24%); composites with a complementary leg improved net results (EW 50/50 smoothed: excess 6.55%, IR 0.559, 2x-fee excess 5.46%).
- Value/quality × volatility conditional interactions explicitly flagged "under-explored".

## Experimental log
| # | Variant | File | Receipt (IC / t) | Decision |
|---|---------|------|------------------|----------|
| E1 | Standalone BP = 1/pb_mrq | factor_bp.py | pending | — |
| E2 | Standalone LV60 = -vol60 | factor_lv60.py | pending | — |
| E3 | Composite 0.5/0.5 rank | factor_combo.py | pending | — |

## Causality self-audit (all variants)
- Only backward-looking ops: `pct_change`, `rolling(60, min_periods=45)` on past returns; `1/pb_mrq` same-date cross-section.
- Cross-sectional `rank(axis=1)` per date uses only same-date information (no time-series normalization).
- Universe mask `(in_csi500==1) & (tradable==1)` applied last; inactive cells NaN.
- No `shift(-k)`, no full-sample medians/quantiles, no lookahead.
