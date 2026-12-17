# Research Notes — sel_bp_lowvol_strat_16y (Tier 4, Value + Low-Vol Attribution)

## Pre-registered hypotheses (written BEFORE any evaluate/backtest run)
Assigned direction: **+1** for all variants (higher factor score ⇒ higher expected 5-day forward return).

- **H1 (Value leg, `factor_bp.py`)**: Cross-sectional rank of book-to-price `1/pb_mrq` (pb>0 masked) has positive RankIC on the CSI500 panel. Value is a known premium but at 5-day horizon may be weak/noisy; expect modest IC, possibly < 0.01.
- **H2 (Low-vol leg, `factor_lowvol.py`)**: Cross-sectional rank of negative 60-day realized volatility of daily returns (`-std(ret, 60)`) has positive RankIC (low-vol anomaly). KB context: `low_turn60` standalone IC ≈ 0.041 (NW t ≈ 7.3) but pure low-risk legs suffer low ex-post beta and weak Top-50 excess — I expect good IC but modest net backtest.
- **H3 (Composite, `factor_combo.py`)**: Equal-weight average of the two cross-sectional ranks, `0.5*rank(bp) + 0.5*rank(-vol60)`, produces **superior net biweekly Top-50 performance vs each standalone leg** (head-to-head on Ann_Excess at 1x/2x fees, IR, and ExPost_Beta), and positive **incremental OLS residual IC** (value and low-vol are only mildly correlated; diversification of signals should help if both legs are individually sound).
- Decision rule (pre-registered): pick the variant with the best 1x-fee Ann_Excess subject to positive residual IC and acceptable turnover; if composite < best standalone net, report honest head-to-head and keep the winner as `factor.py`. Never flip assigned direction.

## Experimental log
- [R1] Recon: schema (real 16y panel, 4130 days × 1681 stocks, 2009-2025), KB queries on low-vol/value/CSI500 strategies. KB warns: low-risk standalone legs have high IC but low beta ⇒ weak Top-50 excess; composites can underperform best standalone leg (fk-p05a).
- [R2] Wrote `factor_bp.py`, `factor_lowvol.py`, `factor_combo.py`. All strictly causal: backward returns only, per-date cross-sectional ranks (no full-sample stats), masked to `in_csi500==1 & tradable==1`, NaN elsewhere.
- [R3] Head-to-head evaluation of the three legs (3 signed receipts).
- [R4] Head-to-head biweekly Top-50 backtests, 0x/1x/2x fee stress (3 signed receipts).

## Decision rationale
(to be filled after receipts)
