# RSI Dev Benchmark Tier 4 — Multi-Factor Strategy Attribution (CSI500, 2009-2025)

Assigned direction: +1. Model call budget: 26.

## KB priors (checked before design)
- `fk-p05a-liquidity-instability-decay` (verified falsification): short-term liquidity/amount-spike
  signals decay post-2021 and LOSE money after fees (17x turnover). => Avoid fast liquidity signals;
  prefer 40-60d+ smoothed turnover.
- `fk-p04d-pit-quality-standalone`: standalone PIT quality weak at 5d (t~1.01); conditional
  value/quality interactions under-explored.

## Pre-registered hypotheses (before any evaluation)
- H1 (value): EP = 1/pe_ttm (positive PE, rank) has positive 5d RankIC; slow => low turnover.
- H2 (quality): PIT ROE weakly positive solo (t<2 expected); diversifier only.
- H3 (TAM): rank(mom120) - rank(turn60 avg) positive; incremental vs mom_230_20/low_turn60 controls.
- H4 (composite): EP+TAM equal-rank composite beats strongest single component on net IR and
  0x/1x/2x fee stress with low turnover.

## Experimental log (signed receipts)
1. **EP solo** (factor_ep.py, dir +1): days=3880, mean RankIC **+0.02758**, NW t(10)=**4.99**, p≈0.000.
   Sub-periods: 2010-16 +0.0279 (t=4.13) / 2017-21 +0.0211 (t=2.27) / 2022-25 +0.0352 (t=2.43) — stable.
   Incremental: resid(size,ind,beta) IC 0.0276 (t=8.81); full-control resid IC **0.0200 (t=6.57)**.
   Implied biweekly top-K turnover **2.14x/yr**; causality PASSED (max_abs_diff 0.0).
   Baseline corrs: vol10 -0.24, beta60 -0.19, low_turn60 +0.22, size +0.01. => KEEP (strongest).
2. **ROE solo** (factor_roe.py, dir +1): days=2598, IC +0.00315, t=0.63, p=0.53 — INSIGNIFICANT.
   Late 2022-25 IC -0.0087 (t=-1.09). Full-ctrl resid t=1.24. => REJECT from composite (H2 falsified
   as solo alpha; consistent with KB prior fk-p04d).
3. **TAM solo** (factor_tam.py, dir +1): days=3880, IC +0.01279, t=2.23, p=0.026.
   Sub-periods: 2010-16 **-0.0057** / 2017-21 +0.0334 / 2022-25 +0.0194 — regime-dependent.
   Full-ctrl resid IC 0.0011 (t=0.30) => alpha spanned by low_turn60 (corr 0.62) + mom_230_20 (0.30).
   Turnover 6.44x/yr. => KEEP as 2nd component for diversification, with honest disclosure that its
   standalone alpha is not incremental to controls.
4. **Composite EP+TAM** (factor.py, dir +1): see receipt below (to be appended).

## Decision rationale
- ROE dropped: insignificant solo, negative 2022-25, would dilute composite (final = 2 components,
  within the mandated 2-3 range).
- Composite = mean of EP & TAM ranks (fillna 0.5 for one-sided NaN), masked to active universe.
5. **Composite backtest** (factor.py, Top-50 biweekly 2017-25): 0x +6.90% / 1x +5.55% (IR 0.387) /
   2x +4.22% (IR 0.282); turn 4.38x/yr; ExPost Beta 0.68. Beats EP solo (-1.03% 1x) and TAM solo
   (+3.40% 1x) on net IR at every fee level. => H4 SUPPORTED.
6. Component backtests: EP 0x/-0.40% 1x/-1.03% 2x/-1.65% (turn 2.22x, beta 0.77);
   TAM 0x/+5.20% 1x/+3.40% 2x/+1.63% (turn 5.99x, beta 0.72). IC-vs-portfolio decoupling for EP
   disclosed; composite dominates on all net metrics.
