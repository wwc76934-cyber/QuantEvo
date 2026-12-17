# Research Notes: sel_bp_lowvol_strat_16y (Tier 4)

## Pre-registered hypotheses (written BEFORE any /evaluate.py run)
Assigned direction: **+1** for all legs (higher score → higher expected 5-day forward return).

- **H1 (Value leg)**: Cross-sectional rank of Book-to-Price `bp = 1/pb_mrq` (cheapness) has positive mean RankIC on the CSI500 active universe, 2009–2025.
- **H2 (Low-vol leg)**: Cross-sectional rank of `-vol60` where `vol60 = std(daily log returns, past 60d)` has positive mean RankIC (low realized volatility → higher future returns, low-vol anomaly).
- **H3 (Composite)**: Equal-weight rank composite `0.5*rank(bp) + 0.5*rank(-vol60)` has mean RankIC ≥ max(H1, H2) standalone, and retains positive **incremental OLS residual IC** after the receipt's full control set (ret5, vol10, low_turn60, mom_230_20, log_float_mv, industry, rolling_beta60). This is the critical falsification gate given KB evidence that a prior verified factor collapsed to t≈1.9 under full controls.
- **H4 (Strategy)**: Biweekly Top-50 TS-CSNet V2 backtest of the composite shows positive Ann_Excess and IR at 1x fees, survives 2x fee stress, with ExPost_Beta and size/industry exposures disclosed, and stable sign across sub-periods.

Mechanism rationale: cheap stocks (high B/P) may be neglected/over-shorted; combining with low volatility filters out the "value trap + high-risk" tail, a classic value+quality-of-risk interaction. Risk: in CSI500 (mid/small caps) the low-vol leg may proxy for low turnover/liquidity, and value may proxy for size — hence the mandatory incremental OLS check.

## Experimental log
### Trial 1 — variant selection harness
- Implemented `factor.py` with `FACTOR_VARIANT` env switch: `value` (rank of 1/pb_mrq), `lowvol` (rank of -vol60), `composite` (0.5/0.5 rank average). All masked to `in_csi500==1 & tradable==1`, strictly backward-looking (rolling 60d std of past returns only; no shifts, no full-sample stats).
- Plan: evaluate `value`, `lowvol`, `composite` head-to-head, then backtest all three (or at least composite vs best standalone) with 0x/1x/2x fee stress.

### Trial 2 — standalone + composite evaluation
(to be filled with signed receipts)

### Trial 3 — strategy backtests & cost stress
(to be filled)

## Decision rules (pre-registered)
- If composite incremental OLS residual IC (full controls) is positive with NW t ≥ 2 → proceed to strategy attribution, verdict `supports` if direction*mean ≥ 0.01 and p ≤ 0.05.
- If composite ≤ best standalone on both raw and incremental IC → report honestly; consider one pre-registered refinement (e.g., 60/40 weighting or vol-conditioned value) before final verdict.
- Never flip direction. `insufficient`/`opposes` are acceptable outcomes.
