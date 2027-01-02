# notes.md — sel_causal_regime_mom_16y (Tier 3, Strictly Causal Volatility-Regime Momentum)

## Assigned direction: +1 (medium-term skip-momentum, long winners)

## Factor under study
`mom_skip = close.shift(20) / close.shift(120) - 1`  (100d momentum, 20d skip), direction +1.

## Prior knowledge (KB, pre-registered before any evaluation)
- fk-p05a/p05b: standalone 230/20 skip-momentum IC ≈ 0.0049–0.0054 (NW t ≈ 0.8), BUT
  orthogonalized residual vs low_turn60/size/beta controls has t ≈ 4.08 → suppression
  confounding; momentum carries incremental info net of low-turnover.
- Momentum is classically regime-dependent: hypothesized to work better in LOW
  market-volatility regimes (trend persistence) and to crash/reverse in HIGH-vol
  regimes (high-vol beta, liquidity shocks, reversals).

## Pre-registered hypotheses (H1–H4), written BEFORE first /evaluate.py run
- H1 (baseline): unconditional mom_skip has small positive RankIC (expected 0.00–0.01,
  likely insignificant standalone, t < 2), consistent with KB prior.
- H2 (regime split, strictly causal): using a rolling 252-day market volatility measure
  computed ONLY from past data (expanding/rolling stats, lagged to avoid same-day
  contamination), mom_skip's RankIC is higher in LOW-vol regimes than in HIGH-vol regimes.
- H3 (causal gating): a strictly causal regime-gated factor (mom_skip × 1{causal vol
  below its own trailing median}) or causal blended factor (mom_skip × w_t, w_t ∈ [0,1]
  decreasing in causal vol) improves overall RankIC and incremental residual IC vs the
  unconditional baseline. RISK (honest): gating halves effective sample and may reduce
  mean IC; gating can also fail — we report honestly if it does.
- H4 (backtest): if H3 holds on IC, the gated/blended variant should show higher
  Ann_Excess / IR on TS-CSNet V2 biweekly Top-50 with similar or lower turnover.

## Causality rules adopted
- Regime variable: market daily return r_m,t = cross-sectional mean of clipped
  per-stock returns (universe-masked). Rolling std over past 252 days of r_m,
  then LAGGED by 1 day (shift(1)) so day-t weight never uses day-t information.
- Regime threshold: trailing 252-day median of the lagged vol series (itself causal,
  min_periods=126), again shift(1). NO full-sample medians/quantiles anywhere.
- Factor cross-section: rank-normalized (percentile) per date — cross-sectional ranks
  use only same-date info, which is causal at prediction time.
- Universe mask: in_csi500==1 & tradable==1; inactive cells → NaN.

## Experimental log (appended per iteration)
- E1 ✔ exp-001-64052b2a (V0_UNCOND): IC -0.00161, t -0.285, p 0.776, days 3880; causal
  regimes low +0.00116 / high -0.00495 (H2 ✔); incr resid IC 0.00977 t 2.83; TO 7.61.
  Decision: proceed to causal gate as pre-registered.
- E2 ✔ exp-002-54012629 (V1_GATE): IC +0.00103, t 0.148, days 2286; incr resid IC 0.01458
  t 3.54; TO 7.38. First attempt errored (AxisMismatch: `mom * gate` Series broadcast on
  columns; fixed with `.mul(gate, axis=0)`). Decision: test smooth blend.
- E3 ✔ exp-003-575a112f (V2_BLEND): IDENTICAL to V1 (IC +0.00103, t 0.148) — per-date scalar
  weight is rank-invariant except at w=0, so the blend degenerates to the gate. Methodological
  finding recorded. Decision: keep V2_BLEND as final (same evidence as V1, superset code),
  verdict `insufficient` (direction*mean=0.001 < 0.01, p=0.88).
- E4 ✔ bt-001-575a112f (V2 blend): Ann_Excess 1x -0.0248, IR -0.1803, TO 5.2113, Beta 1.0622,
  0x -0.0101, 2x -0.0393. bt-002-d109d45a (V0): 1x -0.0220, IR -0.1029, TO 7.5107, Beta 1.0911,
  0x -0.0007, 2x -0.0428. **Gating fails to beat unconditional on strategy level (honest
  negative); only wins on turnover and 2x-fee stress.**
