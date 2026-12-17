# Research Notes — sel_bp_lowvol_strat_16y (Tier 4, Value + Low-Volatility Attribution)

## Pre-registered hypotheses (written BEFORE any /evaluate.py run)

Assigned direction: **+1** (higher factor score => higher expected 5-day forward return).

- **H1 (standalone value leg)**: Book-to-Price `BP = 1/pb_mrq` (pb_mrq > 0, else NaN) has positive
  cross-sectional RankIC on the CSI500 active universe at the 5-day horizon. Prior KB: no verified
  BP standalone result; classic value anomaly, expect modest positive IC, possibly concentrated in
  specific regimes.
- **H2 (standalone low-vol leg)**: `LowVol60 = -std(daily hfq_close returns, 60d)` has positive
  RankIC (low realized volatility outperforms). KB prior: `low_turn60` IC≈0.041 (t≈7.3) is the
  closest verified relative; vol60 itself untested in KB.
- **H3 (composite)**: Equal-weight blend `0.5*z(BP) + 0.5*z(LowVol60)` (cross-sectional rank-z per
  date) produces *superior* net biweekly Top-50 TS-CSNet V2 performance vs each standalone leg, and
  positive *incremental* OLS residual IC after controls (ret5, vol10, low_turn60, mom_230_20,
  log_float_mv, industry, rolling_beta60). Risk: BP and LowVol may be largely redundant with
  low_turn60/size; composite may fail the incremental test even if standalone legs work.
- **H4 (fee stress)**: Composite turnover should be low (both legs are slow-moving), so net excess
  at 1x/2x fees should degrade gracefully; ExPost_Beta expected < 1 (defensive tilt).

## Experimental log

| # | Action | Result |
|---|--------|--------|
| 0 | KB queries (low volatility / value / turnover) | low_turn60 IC≈0.041 t≈7.3; its full-control residual IC only 0.0037 (t≈1.9); no BP/vol60 standalone evidence |
| 1 | Evaluate standalone BP (`factor_bp.py`) | IC 0.02495, t=3.71, p=0.00021; 全控残差IC 0.01029 (t=2.70); 分期 0.026/0.006/0.046 (2017-21弱); 换手2.0 |
| 2 | Evaluate standalone LowVol60 (`factor_lv.py`) | IC 0.04516, t=7.02; 全控残差IC 0.01481 (t=5.37); 分期 0.037/0.041/0.064 全正; 换手5.37; 与low_turn60相关0.63 |
| 3 | Evaluate composite 50/50 (`factor.py`) | IC 0.04116, t=5.86; 全控残差IC 0.01453 (t=4.05); 分期 0.039/0.028/0.062 全正; 换手3.55 |
| 4 | Backtest BP | 1x Ann_Excess −0.48%, IR −0.05, 0x +0.11%, 2x −1.06%, 换手2.05, ExPost_Beta 0.780 |
| 5 | Backtest LowVol60 | 1x −1.68%, IR −0.22, 0x −0.35%, 2x −2.99%, 换手4.67, ExPost_Beta 0.607 |
| 6 | Backtest composite | 1x +0.19%, IR −0.04, 0x +1.13%, 2x −0.75%, 换手3.31, ExPost_Beta 0.674 → 三档费率下均优于两条独立腿 |
| 7 | 试探: 0.3BP+0.7LV 加权变体 | pending |

## Decision rules (pre-registered)
- If a standalone leg has |t10| < 2 or wrong sign => it is a candidate for down-weighting/removal.
- Composite must beat BOTH legs on (a) RankIC and (b) net 1x-fee Ann_Excess to be declared superior;
  otherwise final factor = best standalone leg, verdict reflects honest evidence.
- Incremental OLS residual IC is the primary scientific gate; backtest is the economic gate.
