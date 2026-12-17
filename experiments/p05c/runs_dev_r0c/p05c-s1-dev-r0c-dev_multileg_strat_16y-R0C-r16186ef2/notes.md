# Research Notes — dev_multileg_strat_16y (Tier 4, Multi-Factor Strategy Attribution)

Assigned direction: +1 (higher score => higher expected 5d open-to-open return).
Universe: CSI500 members (in_csi500==1 & tradable==1). Panel: real 16y, 2009-01-05..2025-12-31, 4130 days, 1681 stocks.

## Prior knowledge (KB queries, before any evaluation)
- `fk-p05b-lowturn-mom-suppression` (verified_historical_finding): standalone low_turn60 IC 0.04237 but weak Top50 excess (+2.24%) and low Beta (0.675); standalone skip-mom IC only 0.00543 BUT orthogonalized residual t=4.08 (real incremental value). EW 50/50 lowturn+skipmom, smoothed 20d: excess 6.55%, IR 0.559, 2x-fee excess 5.46%. Short-horizon reversal/cooling legs (>6.4x turnover) fail 2x fees.
- `fk-p05a-lowturn-vs-momentum-decomp`: composite IC 0.02711 < standalone lowturn 0.04068, but backtest IR 0.564, turnover 3.64, Beta 0.744; composite size corr 0.459 (must disclose/control).
- Prior agent runs failed on execution/deliverables — keep factor.py simple, robust, NaN-safe.

## Pre-registered hypotheses (written BEFORE evaluation)
- H1 (turnover leg, single): `low_turn60_s` = -(mean daily turn over past 60d), cross-sectional ranked, 20d causal smooth. Expect positive RankIC (~0.03-0.04), low turnover, but weak standalone Top50 excess (KB).
- H2 (momentum leg): `skip_mom_s` = 230d-skip-20d momentum = close[t-20]/close[t-230]-1, ranked. Expect small standalone IC but positive incremental OLS residual IC vs lowturn+controls (KB t≈4).
- H3 (valuation/volatility leg): `low_vol_s` = -(std of daily log returns over past 60d), ranked. Distinct risk family; expect positive IC, low correlation to turnover leg.
- H4 (composite): 2-leg 50/50 (lowturn+skipmom) and 3-leg 40/40/20 (lowturn+skipmom+lowvol), rank-averaged then 20d causal smooth. Expect: composite IC slightly below pure lowturn (dilution) but HIGHER backtest net IR, controlled turnover, higher 2x-fee excess than any standalone leg (KB-supported).
- Falsification criteria: if composite 2x-fee excess <= best standalone leg's 2x-fee excess, or composite turnover explodes, the multi-leg claim is falsified and we fall back to the strongest single leg.

## Experimental log
(to be filled after each signed receipt)
