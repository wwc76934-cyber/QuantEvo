# Research Notes — real_lowturn_mom_16y (Tier 4, Direction 1)

## Context (from KB, prior P04-d/P05-A receipts)
- Composite b25ee50d = (Ret230-Ret20)*(1.5-rank(mean60(turn))), smoothed 20d: RankIC 0.02711;
  2017-2025 biweekly Top50: AnnExcess +6.52%, IR 0.564, turnover 3.64x, exPost Beta 0.744.
- Standalone low_turn60: RankIC 0.04068 (NW t=7.31) — HIGHER than composite.
- Standalone low_turn60 smoothed 20d: 0.03482. Standalone skip-momentum: 0.0049 (t=0.81), insignificant.
- Composite neutralized (size/ind/beta): 0.02709 (t=9.04); corr(log_mv)=0.4594, ind R2=0.1841, corr(beta)=-0.1917.
- Lockups: 189 affected rebalances, 3 distinct stocks, peak locked weight 4.33%.

## Pre-registered hypotheses (BEFORE any new evaluation)
- H1 (replication): standalone low_turn60 RankIC ~0.041, dominates composite on IC.
- H2 (replication): standalone skip-momentum insignificant (~0.005, |t|<2).
- H3 (dilution): composite IC < low_turn60 IC ⇒ momentum DILUTES low turnover cross-sectionally.
- H4 (incremental): momentum residualized vs low_turn60 has ~0 incremental IC (|t|<2) ⇒ no incremental info.
- H5 (reverse residual): low_turn60 residualized vs momentum keeps IC ≈ 0.040 ⇒ low turn carries the signal.
- H6 (risk, not IC): composite may still differ in backtest via lower exPost Beta (KB corr(beta)=-0.19) and
  lower turnover; but AnnExcess/IR expected ≤ standalone low-turn because IC is lower.
- H7 (neutralization): neutralized low_turn60 retains most IC (≥0.030) ⇒ not a pure size proxy.
- H8 (smoothing): smoothing trades IC for lower implied turnover; 10d better trade-off than 20d.
- Decision rule: final factor = best (IC, NW t, net-of-fee backtest IR) trade-off with honest attribution;
  direction fixed +1; no post-hoc flips. Negative/insufficient outcomes reported honestly.

## Experimental log (appended as receipts arrive)
