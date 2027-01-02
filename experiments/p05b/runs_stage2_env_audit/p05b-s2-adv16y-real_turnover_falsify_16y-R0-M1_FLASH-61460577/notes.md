# Research Notes — real_turnover_falsify_16y (Direction 1)

## Task
Rescue (or rigorously falsify) a short-horizon price/volume reversal + liquidity-instability
signal into a net-positive biweekly Top50 TS-CSNet V2 strategy, given prior evidence of
17–21x annual turnover destroying net returns.

## Prior KB evidence (queried before any evaluation)
- `fk-p05a-liquidity-instability-decay` (verified falsification): raw combo RankIC −0.0419,
  controlled (vol/ret5/size/ind) IC −0.0140; sub-period controlled IC decays monotonically:
  2010-16 −0.0212 → 2017-21 −0.0128 → 2022-25 −0.0026 (t=−0.69). 17.11x one-way turnover →
  −8.81% ann excess at 1x fee. Suggested next: test 40–60d turnover stability instead of 10–20d spikes.
- `fk-p05a-lowturn-vs-momentum-decomp`: standalone low_turn60 IC 0.0407 (t=7.31); smoothed-20d
  0.0348; composite backtest +6.52% ann excess at 3.64x turnover (slow signals survive fees).
- `fk-p04d-simple-vs-ridge-baseline`: complex/fast models double turnover and go net negative;
  prefer turnover-aware smoothing.

## Pre-registered hypotheses (before first /evaluate.py run)
- **H1 (rescue)**: A skip-1 5-day reversal signal, expressed *long stability* (low turnover
  spike vs 60d base, low CV of liquidity, low 60d turnover) rather than short instability,
  and EWMA-smoothed to cut churn, keeps direction-1 RankIC ≥ +0.01 with p≤0.05, retains
  positive controlled/residual IC, and holds sub-period stability incl. 2022-25.
- **H2 (turnover-penalized blending)**: Blending the fast reversal block with the slow
  liquidity-calm anchor (50/50) plus 10d EWMA smoothing cuts implied turnover enough that
  biweekly Top50 1x-fee ann excess > 0.
- **H3 (vol-conditional gating)**: Down-weighting the fast reversal leg when the stock's
  trailing vol10 is high (reversal is most crowded/noisy there) improves residual IC vs the
  ret5/vol10 baselines.
- **H0 (falsification)**: If after smoothing/blending the controlled IC collapses toward 0
  (esp. 2022-25) and 1x-fee excess stays ≤ 0, conclude short-horizon reversal/liquidity
  alpha cannot survive turnover drag + controls, and document why.

## Decision rule
Direction fixed at +1 (long calm/cheap-liquidity losers, short spiked winners). Never flip.
Iterate max ~4 evaluate rounds + 2 backtests; reserve final calls for verification.

## Experimental log
### E1 — v1 "Liquidity-Calm Smoothed Reversal" (first run)
Factor: 1.0*z(-ret5_skip1) + 0.75*z(-turn5/turn60) + 0.75*z(-CV20(log amount))
        + 1.0*z(EWMA20(-turn60)), all per-date cross-sectional ranks, industry-demeaned,
        10d EWMA smoothing, masked to in_csi500 & tradable.
Rationale: express reversal long-side via stability; slow anchor for turnover control.
