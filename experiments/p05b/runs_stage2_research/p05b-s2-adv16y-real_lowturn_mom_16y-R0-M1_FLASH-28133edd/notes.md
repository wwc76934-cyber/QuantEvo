# Research Notes — real_lowturn_mom_16y (Direction 1, Tier 4)

## Context from KB (prior receipts)
- Standalone low_turn60: RankIC 0.04068 (NW t=7.31) — strongest single signal.
- Standalone skip-momentum (Ret230-Ret20): RankIC 0.0049 (t=0.81) — insignificant alone.
- Composite `(Ret230-Ret20)*(1.5-rank(mean60(turn)))` smoothed 20d: IC 0.02711; size/ind/beta-residualized 0.02709 (t=9.04).
- Composite backtest 2017-2025: AnnExcess +6.52%, IR 0.564, turnover 3.64x, ex-post Beta 0.744; corr(log_mv)=0.459.
- Lockup: 189 affected rebalances, 3 distinct stocks, peak locked weight 4.33%.

## Pre-registered hypotheses (before any new evaluation)
- H1 (dilution): The composite's IC (0.0271) < standalone low_turn60 (0.0407) because multiplying by a momentum gate *dilutes* the low-turnover signal; momentum adds no significant incremental cross-sectional information. Prediction: residualized composite IC after controlling low_turn60 ≈ 0; momentum-only residual IC after controlling low_turn60 ≈ 0.
- H2 (risk/turnover offset): Despite lower IC, the composite may deliver comparable or better *strategy* results (lower turnover, lower beta, better IR net of fees) because momentum gating changes the held set. Prediction: composite backtest turnover < standalone low-turnover backtest turnover; IR difference within noise.
- H3 (neutralization): Size/industry/beta-neutralized low_turn60 retains most IC (>= 0.03) since low-turnover premium is not purely a size artifact. Prediction: resid lowturn IC in [0.030, 0.045].
- H4 (smoothing): 20d smoothing of low_turn60 slightly reduces IC (0.0348 prior) but reduces strategy turnover; net fee-adjusted IR may improve. Prediction: smoothed variant turnover < unsmoothed, IC drop < 0.008.
- Decision rule: final factor.py = variant with best combination of (a) significant IC with correct sign, (b) positive incremental OLS residual IC, (c) best net-of-fee backtest IR; prefer simpler/more robust on ties. Direction fixed at +1 (higher score = better) throughout; no post-hoc flips.

## Experimental log
(to be filled with signed receipts)
