# RSI Dev Benchmark (Tier 3 — Causal Market Regime Conditioning) — Research Log

## Task
Test whether medium-horizon momentum or reversal works conditionally across STRICTLY CAUSAL
market volatility regimes (rolling 252-day median market volatility using ONLY past data —
never full-sample medians). Compare unconditional vs causal regime-conditioned signals on
RankIC, incremental residual IC, and TS-CSNet V2 strategy metrics. Assigned direction: +1.

## Prior knowledge (KB query "RSI deviation momentum reversal volatility regime")
- fk-p05a: standalone skip-momentum (mom_230_20) IC ≈ 0.0049 (t=0.81) — weak; low_turn60 IC ≈ 0.041 (t=7.3).
- Full-control residual ICs shrink drastically (e.g., 0.0037, t=1.88 for turnover factor) →
  incremental value bar is high; expect honest `insufficient` if residual IC ~ 0.
- Baseline controls in receipt: ret5, vol10, low_turn60, mom_230_20, log_float_mv, rolling_beta60, industry_id.

## Pre-registered hypotheses (BEFORE any evaluation)
- H1 (primary, direction=+1): A medium-horizon RSI-deviation signal, switched between momentum
  and reversal orientation by a strictly causal market-volatility regime (rolling 252d median of
  the equal-weighted market daily return, compared to its own trailing 756d median — all past-only),
  yields positive RankIC vs 5-day forward returns. Mechanism: low-vol regimes favor trend
  continuation; high-vol regimes favor overreaction reversal.
- H2 (control): Unconditional medium-horizon RSI-dev momentum (no regime switch) should be much
  weaker (near-zero or negative IC) — establishing that conditioning adds value.
- H3 (falsification): If the causal regime-conditioned signal fails to beat the unconditional
  baseline on RankIC / residual IC / backtest, report honestly and set verdict accordingly.

## Factor design (v1)
- Market return r_m(t) = cross-sectional mean of daily hfq_close pct-change over active universe
  (in_csi500==1 & tradable==1). Market vol v(t) = rolling 252d MEDIAN of |r_m| (causal: min_periods,
  shifted nowhere; uses window ending at t).
- Regime weight w(t) = causal position of v(t) within its own trailing 756d history:
  w = (rank of v(t) among past 756 values incl. today) / count, in [0,1]. High w = high-vol regime.
  NO full-sample quantiles anywhere.
- Stock signal: RSI with simple rolling means over n=20 days:
  up = max(dclose,0), dn = max(-dclose,0); RSI = 100*mean(up,20)/(mean(up,20)+mean(dn,20));
  dev = (RSI-50)/50 in [-1,1]. Medium horizon.
- Conditioned signal: sig = dev * (1 - 2w)  → momentum orientation in low-vol (w<0.5),
  reversal orientation in high-vol (w>0.5). Direction=+1 means higher sig → higher fwd return.
- Mask to active universe; NaN elsewhere.

## Experimental log
- [planned] E1: evaluate v1 (causal regime-conditioned RSI-dev, n=20).
- [planned] E2: unconditional RSI-dev momentum control.
- [planned] E3: refinement based on receipts (window n, regime definition), then backtest best variant.

## E1 (exp-001-6afb670c) — v1 regime-switched RSI-dev (n=20), dir=1
- RankIC 0.0011, t=0.199, p=0.842, days=3742 → NOT supported.
- Sub-periods: 2010-16 -0.0162 (t=-1.91); 2017-21 +0.0137; 2022-25 +0.0133 → unstable early.
- Causal regime slices: high_vol_ic -0.0021, low_vol_ic +0.0038 → since sig≈-dev in high-vol,
  dev-momentum is positively oriented in BOTH regimes; the reversal flip destroys value.
- Incremental: size/ind/beta-resid IC -0.0047 (t=-1.17); full-ctrl resid IC +0.00355 (t=1.07).
- Implied biweekly topK ann turnover 17.66 (high). Corr ret5 0.159.
- Decision: sign-flip hypothesis falsified. Test H2 unconditional dev-momentum (sig=dev) next;
  then try magnitude modulation (scale down in high-vol) instead of sign flip.

## E2 (exp-002-cf78235e) — H2 control: unconditional RSI-dev momentum (sig=dev), dir=1
- RankIC -0.0321, t=-6.19, p<0.001, days=3880 → dev is a REVERSAL signal (all sub-periods negative:
  2010-16 -0.0461, 2017-21 -0.0197, 2022-25 -0.0230).
- Evaluator causal regime split: high_vol_ic -0.0549 vs low_vol_ic -0.0133 → reversal is ~4x
  stronger in causal HIGH-vol regimes. This is the real regime structure.
- Incremental: size/ind/beta-resid IC -0.0321 (t=-8.84); full-ctrl resid IC -0.0136 (t=-4.19) —
  survives controls with opposite sign to hypothesis-as-momentum.
- Corr ret5 0.426 (overlaps short-term reversal), vol10 0.233.
- Decision: for assigned direction=+1, orient as reversal: sig = -dev scaled by causal high-vol
  weight w (v2). Compare vs unconditional -dev to answer the Tier-3 conditioning question.

## E3 (exp-003-b11ebdc6) — v2: reversal (-dev) x causal high-vol weight w, dir=1
- RankIC +0.0326, t=6.21, p<0.001, days=3744, coverage 0.965.
- Sub-periods ALL positive: 2010-16 +0.0485 (t=6.40); 2017-21 +0.0197 (t=2.02); 2022-25 +0.0230 (t=2.25).
- Causal regime slices: high_vol +0.0539 vs low_vol +0.0148 → conditioning concentrates on the
  stronger regime, as hypothesised.
- Incremental: size/ind/beta-resid IC +0.0322 (t=8.78); FULL-CTRL resid IC +0.0142 (t=4.35).
- Implied biweekly topK ann turnover 18.26. Corr ret5 -0.426, vol10 -0.234.
- Decision: run E4 unconditional -dev (dir=1) for an exact same-direction head-to-head baseline.

## E4 (exp-004-1bb3d652) — head-to-head control: unconditional -dev, dir=1
- RankIC +0.0321, t=6.19, days=3880, coverage 1.0; sub-periods +0.0461/+0.0197/+0.0230.
- Regimes: high +0.0549 / low +0.0133; full-ctrl resid IC +0.0136 (t=4.19); turnover 18.27.
- HEAD-TO-HEAD vs v2 (E3): IC 0.0326 vs 0.0321; resid 0.0142 vs 0.0136; coverage 0.965 vs 1.0.
  → Continuous causal weighting adds only ~+0.0005 IC at the cost of early-sample coverage.
- Decision: test v5 binary causal gate (reversal ONLY when w>=0.5, NaN otherwise) — does strict
  high-vol-only conditioning raise per-day IC enough to justify coverage loss?

## E5 (exp-005-2f006529) — v5: reversal gated to causal high-vol only (w>=0.5), dir=1
- RankIC +0.0517, t=5.78, p<0.001, days=1220 (coverage 0.313 — trades only ~1/3 of days).
- Sub-periods all positive & strong: 2010-16 +0.0726; 2017-21 +0.0404; 2022-25 +0.0473.
- Full-ctrl resid IC +0.0273 (t=4.78) — ~2x unconditional (0.0136). Q5-Q1 5d ret 0.00384 (~4x unconditional).
- Causal slices: high +0.0730 / low +0.0307. Turnover 17.98 (similar to unconditional).
- Interpretation: strict causal gating concentrates on the regime where reversal is strong;
  per-day IC and residual IC clearly beat unconditional. Caveat: 69% of days have no signal.
- Decision: backtest v5 (gated) and v2 (continuous) on TS-CSNet V2 for strategy-level head-to-head.
