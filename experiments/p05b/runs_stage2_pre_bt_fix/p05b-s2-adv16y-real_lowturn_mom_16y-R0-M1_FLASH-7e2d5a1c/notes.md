# notes.md — real_lowturn_mom_16y (Tier 4), Direction 1

## Context (from KB query, asset fk-p05a-lowturn-vs-momentum-decomp)
- Prior P04-d/P05-A: composite `(Ret230-Ret20)*(1.5-rank(mean60(turn)))` smoothed 20d → common-sample RankIC 0.0271;
  2017-2025 biweekly Top50 ann excess +6.52%, IR 0.564, turnover 3.64x, ex-post Beta 0.744.
- Standalone low_turn60 IC 0.0407 (t=7.31); smoothed20 0.0348; standalone skip-mom 0.0049 (t=0.81, n.s.).
- Composite carries corr 0.459 with log float mv, ind R² 0.184, corr -0.19 with beta.
- Open question flagged by KB: "unverified incremental value of momentum over low_turn60".

## Pre-registered hypotheses (BEFORE any evaluation in this session)
- **H1 (primary)**: Low turnover alone explains the composite's cross-sectional predictive power.
  Prediction: IC(low_turn60) > IC(composite); momentum residualized on low_turn60 (+size/ind/beta) has IC ≈ 0 (|t| < 2).
  If instead residualized momentum keeps significant IC, momentum adds genuine incremental information → H1 falsified.
- **H2 (strategy)**: The composite's 2017-2025 backtest edge is carried by the low-turnover leg.
  Prediction: standalone smoothed low-turnover matches or beats composite net ann excess at ≤ similar turnover and lower ex-post Beta.
  If standalone low-turn backtest is materially worse (net excess gap > 2%/yr), momentum contributes return via risk shaping → H2 falsified.
- **H3 (neutralization)**: Low-turnover IC survives size/industry/beta neutralization with ≥ 60% of raw IC retained
  (prior composite retained 0.02709 vs 0.02711 raw, but low_turn itself untested neutralized).
- **H4 (smoothing)**: 20d smoothing of the low-turn score cuts implied turnover with modest IC cost (0.0407→~0.035 per KB);
  horizons 5/10/20/40d mapped to pick turnover-IC-efficient point.
- **H5 (dilution)**: Multiplicative momentum modulation *dilutes* low-turn IC (0.0407 → 0.0271) without adding return;
  an additive blend rank(low_turn)+rank(mom) should sit between the two standalone ICs and add nothing significant over low_turn alone.

## Decision rules (pre-registered)
- Final factor = variant with best (net backtest excess, then IC) among {lowturn_s20, composite, neutralized lowturn_s20, blend},
  provided causality pass and sub-period stability (no sub-period with sign flip at |t|>2 against direction).
- Honest verdict: if residualized momentum IC ≈ 0 and standalone low-turn ≥ composite everywhere → verdict "supports" H1 with
  direction 1 on the low-turnover mechanism (momentum demoted to modulation/dilution), else "insufficient"/"opposes" as evidence dictates.
- Never flip direction post-hoc. Negative results recorded verbatim.

## Experimental log (appended as receipts arrive)
- exp matrix planned: A1 lowturn60 raw | A2 lowturn60 s20 | A3 mom230-20 standalone | A4 composite replication |
  B1 lowturn resid(size/ind/beta) | B2 composite resid | C1 blend additive | D1-D4 smoothing 5/10/20/40 |
  Backtests: composite vs lowturn_s20 (+ best neutralized) with 0x/1x/2x fee stress; sub-periods 2010-16/2017-21/2022-25 from receipts.
