# Research Notes — sel_causal_regime_mom_16y (Tier 3, Strictly Causal Volatility-Regime Momentum)

## Pre-registered hypotheses (written BEFORE any /evaluate.py run)

- **Assigned direction: +1** (long winners). Signal core: skip momentum
  `mom = hfq_close.shift(20) / hfq_close.shift(120) - 1` (medium-term, 1m-skip-6m).
- **H1 (baseline):** Unconditional mom has small positive RankIC on the 16y CSI500 panel.
  KB context: standalone 230/20 skip momentum was weak (IC≈0.005, t≈0.81, asset fk-p05a),
  so I expect H1 to be marginal (t likely < 2).
- **H2 (causal regime gating):** Momentum's efficacy is regime-dependent. Using ONLY past data,
  define market volatility regime from the equal-weighted market daily return's trailing
  252d std (vol252_t), and a strictly causal regime threshold = expanding median of all
  *past* vol252 values (vol252.shift(1) expanding median; NO full-sample medians).
  - **V1 hard gate:** mom kept in LOW-vol regime, set to NaN (excluded) in HIGH-vol regime.
    Prediction: gated IC >= unconditional IC; high-vol dates contribute noise/negative IC.
  - **V2 soft blend:** continuous causal gate w_t = clip(1 - (vol252_t - thr)/(0.25*thr), 0, 1),
    factor = w_t * cross-sectional z-score of mom. Prediction: V2 >= V0 in IC and residual IC.
- **H3 (incremental value):** After OLS residualization on the receipt controls
  (ret5, vol10, low_turn60, mom_230_20, log_float_mv, industry, beta60), the regime-gated
  variant retains positive residual IC. Note mom_230_20 is itself a control, so our 120d
  window must add orthogonal content or the residual IC will collapse.
- **H4 (backtest):** If causal gating helps IC, the gated variant should also improve
  TS-CSNet V2 biweekly Top-50 Ann_Excess / IR vs the unconditional variant at comparable turnover.
  Honest reporting if gating fails to beat the unconditional baseline.

## Strict causality contract (all variants)

- Only `shift(+k)` (past) operations; no `shift(-k)`, no full-sample stats.
- Regime threshold at date t uses expanding median of vol252 over dates < t (shift(1) before expanding).
- Universe mask: `in_csi500 == 1 & tradable == 1`; inactive cells = NaN.

## Experimental log

| # | Variant | Description | Receipt (RankIC / t / resid-IC) | Decision |
|---|---------|-------------|-------------------------------|----------|
| (pending) |
