# Research Notes — rsi_dev_regime_cond (Tier 3, direction = +1)

## Task
Test whether medium-horizon momentum/reversal (RSI-deviation family) works conditionally across
**strictly causal** market volatility regimes (rolling 252d median of market volatility, trailing
window only — NEVER full-sample medians). Compare unconditional vs causal regime-conditioned
signals on RankIC, incremental residual IC, and TS-CSNet V2 strategy metrics.

## Pre-registered hypotheses (before any /evaluate.py run)

- **H1 (unconditional baseline):** RSI-deviation reversal `50 - RSI14` (direction +1: oversold
  stocks rebound over the next 5 days) has positive mean 5-day RankIC in CSI500 2009–2025.
  Expect mean IC >= 0.02. Known risk: high correlation with `ret5` baseline → weak residual IC.
- **H2 (causal regime conditioning):** Conditioning *signal content* (not scale) on a strictly
  causal market-vol regime improves IC:
  - `mkt_vol20_t` = cross-sectional median over active stocks of per-stock trailing 20d realized
    vol of daily returns (uses data up to and including t only).
  - `regime_med_t` = trailing 252-day rolling median of `mkt_vol20` (trailing window, causal).
  - High-vol regime (`mkt_vol20_t > regime_med_t`): reversal signal `50 - RSI14`.
  - Low-vol regime: momentum signal `RSI14 - 50`.
  - Rationale: in stressed/high-dispersion markets overshoots mean-revert; in calm markets
    medium-horizon drift persists.
- **H0-methodological (pre-registered):** multiplying a cross-sectional signal by a *market-level*
  regime scalar leaves per-date cross-sectional RankIC unchanged (positive scaling is
  rank-preserving). Therefore any regime conditioning that "works" must change the
  cross-sectional ordering (sign/content flip or different signals per regime), not just scale.

## Decision rule (pre-registered)
- Run H1 first (baseline receipt). Then H2. Keep whichever has better mean RankIC **and** better
  incremental (residual OLS) IC; if conditioning does NOT outperform, keep the unconditional
  baseline and report the failure honestly (`insufficient`/weaker verdict as evidence dictates).
- Never flip assigned direction (+1). Verdict per contract: supports needs days>=100,
  direction*mean >= 0.01, p <= 0.05 (or strong incremental evidence).

## Experimental log

### exp-001 — H1 unconditional RSI-dev reversal (RSI14), direction +1
- Code: `50 - WilderRSI(close, 14)`, masked to `in_csi500==1 & tradable==1`, ewm(min_periods=14)
  trailing only, no shifts, no full-sample stats.
- Receipt (exp-001-93fca3e5): days=3880, mean RankIC **0.03951**, NW t10 **7.07**, p≈0,
  causality PASSED (max_abs_diff 0.0). Sub-periods: 2010-16 IC 0.0628 (t 7.64),
  2017-21 IC 0.0180 (t 1.80), 2022-25 IC 0.0257 (t 2.37). Annual IC positive 15/16 years
  (only 2018 = -0.015).
- Host causal-regime split: high-vol IC **0.06258** vs low-vol IC **0.02042** → reversal works in
  BOTH regimes, ~3x stronger in high-vol. Implied biweekly turnover 16.73x/yr (fast signal).
- Baseline corrs: ret5 -0.622 (expected overlap w/ short-term reversal), vol10 -0.248,
  log_float_mv -0.160, mom_230_20 -0.072, low_turn60 0.030, beta60 0.018.
- Incremental: resid(size,ind,beta) IC 0.03929 (t 9.48); resid(full incl ret5/vol10/low_turn60)
  IC **0.01287** (t **3.58**) → significant incremental value beyond all baselines.
- Decision: H1 confirmed as strong baseline. Proceed to H2 as pre-registered (sign-flip in
  low-vol), while noting host stats predict it will UNDERPERFORM (low-vol reversal IC is +0.020,
  flipping discards it). This is the honest causal-conditioning test the task requires.

### exp-002 — H2-inverted (accidental): momentum in high-vol, reversal in low-vol
- Code bug: `reversal.where(~high_vol, momentum)` puts momentum where high_vol is True — the
  OPPOSITE of the pre-registered H2 and of the docstring. Logged honestly; result still
  informative as the mirror test.
- Receipt (exp-002-c61f4e7d): days=3880, mean RankIC **-0.01514**, t **-2.70**, p=0.007,
  causality PASSED. Regime split: high-vol IC -0.0503 (momentum in high-vol is strongly bad ⇔
  reversal strong there, consistent with exp-001's +0.0626), low-vol IC +0.0139 (reversal in
  low-vol, consistent with exp-001's +0.0204). Full-ctrl resid IC -0.0129 (t -3.81).
- Interpretation: the regime asymmetry is REAL and reproducible from two independent runs:
  high-vol days carry ~3x the reversal IC of low-vol days; momentum never wins in either regime.

### exp-003 — H2 corrected: reversal in high-vol, momentum in low-vol
- Receipt (exp-003-e5a048eb): days=3880, mean RankIC **0.01514**, t **2.70**, p=0.007,
  causality PASSED. Regime split: high-vol IC 0.0503, low-vol IC -0.0139 (momentum in low-vol
  destroys the +0.0204 baseline reversal edge there). Full-ctrl resid IC 0.0129 (t 3.81).
  Exact mirror of exp-002, as expected from the sign flip.
- **Verdict on H2: causal regime conditioning via sign-flip FAILS to outperform the
  unconditional baseline (0.0151 vs 0.0395).** Reported honestly. The vol regime modulates
  reversal STRENGTH (3x in high-vol) but never justifies flipping to momentum.
- Next: test whether a gentler conditioning — keeping reversal in both regimes but switching
  RSI horizon (fast RSI14 in high-vol, slower RSI60 in low-vol) — can beat the baseline.
  First measure standalone RSI60 reversal (exp-004), then the conditional blend (exp-005).
- Decision: run corrected H2 (reversal in high-vol, momentum in low-vol) as pre-registered;
  then test one constructive variant (H3) that keeps reversal in both regimes but sharpens it
  in high-vol via deviation gating, which changes rankings without discarding low-vol reversal.
