# Research Notes: sel_causal_regime_mom_16y (Tier 3, Strictly Causal Vol-Regime Momentum)

## Pre-registered hypotheses (written BEFORE any evaluation)
- H0 (baseline): Unconditional medium-term skip-momentum mom = close.shift(20)/close.shift(120)-1, direction +1.
  Prior KB evidence: 230/20 skip-mom standalone IC ~0.005 (t~0.8) but residual t=4.08 after low_turn60 control
  (suppression). Expect weak standalone RankIC (|IC| < 0.01, likely insignificant).
- H1 (LOW-vol gate): Momentum works better in LOW market-volatility regimes (trend continuation, risk-on).
  Gate: strictly causal rolling 252d market vol (EW universe daily returns, std over past 252d, shifted 1d),
  regime = vol < expanding-median(vol) (expanding median uses only PAST vol values; NO full-sample stats).
  Prediction: gated RankIC > unconditional RankIC; incremental residual IC stays significant.
- H2 (HIGH-vol gate): Alternative — momentum works in HIGH-vol regimes (dispersion/overreaction continuation).
  Test symmetric gate to avoid post-hoc direction picking.
- H3 (blended/soft): Continuous causal tilt w_t in [0.3, 1.0] (1 in LOW, 0.3 in HIGH) preserves coverage while
  down-weighting the disfavored regime; plus stock-level interaction variant (in HIGH regime, keep momentum
  only for low-own-vol stocks) as a cross-sectionally varying gate.
- Decision rule: adopt gating ONLY if it beats unconditional on BOTH mean RankIC (Newey-West t) and
  incremental residual IC, AND improves TS-CSNet V2 backtest (Ann_Excess / IR net of fees). Otherwise report
  honest failure of causal gating vs unconditional baseline.

## Experimental log
(exp 001..) appended below as receipts arrive.

