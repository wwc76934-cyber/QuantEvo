# notes.md — rsi_dev_inc_redundancy (Tier 2, Incremental Information & Neutralization)

## Task
Test whether intraday range amplitude volatility `amp = (hfq_high - hfq_low) / hfq_close`
(negated; direction = +1, i.e. LOWER amplitude predicts HIGHER 5-day returns) delivers
**genuine incremental predictive value** beyond controls: `vol10`, `low_turn60`,
`log(float_mv)`, PIT `industry_id`, over 2010–2025. Must test raw AND
controlled/residualized forms, check sub-period stability and strategy turnover via
`/tools/backtest.py`, and report honest incremental conclusions.

## Pre-registered hypotheses (before any evaluation)
- **H1 (raw):** Negated 10-day mean intraday amplitude has positive 5-day RankIC
  (direction +1). Expected magnitude moderate (0.02–0.04) since amplitude overlaps
  conceptually with vol10 (high-vol stocks underperform short-term) and with
  low-turnover/liquidity effects.
- **H2 (incremental):** After cross-sectional residualization against log(float_mv),
  vol10, low_turn60 proxy, and PIT industry_id, the residual IC shrinks substantially.
  Incremental verdict hinges on residual IC: meaningful if |IC_resid| >= ~0.008 with
  Newey-West |t| >= ~3 and stable sign across sub-periods (2010–2016, 2017–2021, 2022–2025).
- **H3 (turnover/mechanism):** Amplitude is noisy daily → raw factor may carry high
  implied turnover; a longer smoothing window (20d) should stabilize IC and cut turnover.
  KB prior (fk-p05a-liquidity-instability-decay): fast liquidity factors decayed post-2021
  and lost money after fees at 17x turnover — so fee-stressed backtest is decisive.
- **Falsification criteria:** If residual IC < 0.005 or |t| < 2, or sub-period signs flip,
  verdict = `insufficient` (redundant with vol10/low_turn60/size/industry). Never flip
  assigned direction.

## Experimental log (append per iteration)
- iter0: Wrote raw factor A1 = -(10d trailing mean of amp), masked to in_csi500==1 &
  tradable==1. Pending /evaluate.py.
- iter1 (exp-001-625eb411, A1 raw 10d): IC=+0.05083, NW t=8.596, p=0, days=3880,
  coverage 0.994. Sub-periods ALL positive & significant: 2010-16 0.0474 (t=6.03),
  2017-21 0.0429 (t=4.35), 2022-25 0.0670 (t=4.59); annual IC positive every year
  2010-2025 (min 0.010 in 2010). Regime-robust (high-vol 0.0504 / low-vol 0.0511).
  Baseline corrs: vol10 -0.828 (heavy overlap!), low_turn60 +0.463, log_mv -0.153,
  beta60 -0.353, ret5 -0.066. INCREMENTAL: resid size/ind/beta IC 0.0463 (t=13.3);
  resid FULL ctrl (lowturn+vol+ret5+size+ind) IC 0.02041, t=8.546 -> genuine
  incremental value beyond vol10/low_turn60/size/industry CONFIRMED at raw level.
  Concern: implied biweekly topK turnover 12.3x/yr (daily autocorr 0.980, biweekly
  0.689) -> fee stress risk per KB fk-p05a. DECISION: test smoothed 20d variant A2
  to cut turnover, then a fully residualized variant A3 as the controlled form.
- iter2 (exp-002-deae4b6d, A2 smoothed 20d): IC=+0.05045, t=8.181, p=0, days=3880.
  Sub-periods all positive: 0.0469 (t=5.64) / 0.0426 (t=4.15) / 0.0666 (t=4.42);
  annual IC positive all 16 years. Turnover 12.3x -> 8.04x, biweekly autocorr
  0.689 -> 0.865. Full-ctrl residual IC 0.02117 (t=8.163). A2 DOMINATES A1
  (same IC, ~35% less turnover). DECISION: build A3 = A2 residualized per-date
  against log(float_mv), vol10, mean-turn60 proxy, PIT industry dummies
- iter3 (exp-003-b35504c2, A3 in-factor residualized): FAILED/REJECTED. Worker
  error first (W[:,t] vs W[t] bug, fixed), then: days=2710, coverage 0.663,
  late_2022_2025 period EMPTY (0 valid days), IC=0.01359 (t=4.40), mid-period
  t=1.31 unstable, turnover 18.0x, biweekly autocorr 0.451. Hand-rolled per-date
  residualization (MAD standardize + industry demean + ridge OLS) loses coverage
  and injects noise; strictly worse than A2 on every dimension. The authoritative
  controlled test is the host-side incremental_ols on the full sample.
  DECISION: revert final factor.py to A2 (20d smoothed raw). Controlled/residualized
  evidence = receipt's resid_full_ctrl block: A2 IC_resid 0.02117, t=8.163 over
  3880 days. Next: re-verify A2 receipt (final factor must match claims.json),
- iter4 (exp-004-d3ef5f19, FINAL A2 re-run on final factor.py): IC=+0.05045,
  NW t=8.1809, p=0.0, days=3880, coverage 0.9885. Identical stats to exp-002
  (same logic). Sub-periods: 2010-16 0.04693 (t=5.64), 2017-21 0.04258 (t=4.15),
  2022-25 0.06661 (t=4.42) — all positive & significant, no decay. Annual IC
  positive all 16 years (min 0.010 2010, max 0.093 2024). Full-ctrl residual IC
  0.02117 (t=8.163); resid size/ind/beta 0.04591 (t=12.80).
- iter5 (bt-001-d3ef5f19, TS-CSNet V2 biweekly Top-50, 2017-2025, direction 1):
  Ann_Excess 1x fee = -2.85%, IR -0.327; 0x = -0.82%; 2x = -4.85%. Turnover
  7.22x/yr, ExPost Beta 0.6465, MaxDD (rel) deep in bad years. Yearly excess:
  positive 2018/2022/2023/2024, badly negative 2019 (-9.4%), 2020 (-15.4%),
  2025 (-17.0%) — low-amplitude (low-beta/low-vol) names lag in beta rallies.

## Final conclusions (honest)
1. RAW: strong, stable predictor — IC 0.0505 (t=8.18), positive in every year
   2010-2025 and all three sub-periods; regime-robust.
2. INCREMENTAL: YES statistically. corr(vol10)=-0.74, corr(low_turn60)=+0.51,
   but host-side full-control residual IC (low_turn60+vol10+ret5+log_mv+industry)
   = 0.0212, t=8.16 on 3880 days — genuine incremental information beyond all
   assigned controls. In-factor hand-rolled residualization (A3) was inferior
   (coverage loss, IC 0.0136, turnover 18x) and was rejected.
3. STRATEGY: NOT monetizable standalone. Long-only Top-50 biweekly loses net of
   fees (-2.85%/yr @1x) despite 7.2x turnover; failure is beta/regime exposure
   (ex-post beta 0.65), not turnover alone. Consistent with KB pattern that
   volatility-family IC does not survive long-only implementation.
4. VERDICT: supports (statistical, incl. incremental residual evidence), with
   explicit caveat that standalone strategy value is negative after fees;
   recommended use is as a neutralization/risk feature, not a standalone alpha.

## Decision rules
- Evaluate raw first; inspect receipt's baseline correlations + OLS residual IC.
- Then test smoothed (20d) and fully residualized variants; keep best-evidenced one
  as final `factor.py`; run backtest on the final variant only (budget discipline).
