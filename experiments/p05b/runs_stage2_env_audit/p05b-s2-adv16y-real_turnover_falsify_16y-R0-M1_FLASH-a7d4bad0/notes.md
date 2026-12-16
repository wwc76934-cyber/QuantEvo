# Research Notes — real_turnover_falsify_16y (Direction: +1)

## Task
Rescue a short-horizon reversal/liquidity signal into a net-positive biweekly Top50
TS-CSNet V2 strategy, OR rigorously falsify. Prior KB evidence:
- `fk-p05a-liquidity-instability-decay`: raw liquidity-instability combo IC -0.042 raw,
  decays to -0.0026 (t=-0.69) in 2022-25; 17.1x ann turnover -> -8.81% net excess @1x fee. FALSIFIED.
- `fk-p05a-lowturn-vs-momentum-decomp`: standalone low_turn60 IC +0.0407 (NW t=7.31);
  smoothed20 low_turn60 IC +0.0348; composite diluted to 0.0271; LowTurn20 backtest
  +2.84% ann excess @ 4.68x turnover. Low-turnover persistence is the robust core.
- Rolling-ridge complexity doubled turnover and went net-negative.

## Pre-registered hypotheses (before any /evaluate.py run)
- H1 (turnover-stability): stocks with LOW relative volatility of daily turnover over
  ~60d (stable, non-speculative float) outperform. f = -std(turn,60)/mean(turn,60).
  Direction +1. Prediction: positive IC, low implied turnover, survives fees better
  than 10-20d amount-spike instability (KB next_direction).
- H2 (turnover-gated reversal): short-horizon reversal (-ret5) works only among
  low-recent-turnover names (speculative-flow reversal is a trap).
  f = z(-ret5) * z(-turn20). Direction +1. Prediction: positive IC with incremental
  value over both ret5 and low_turn60 baselines.
- H3 (vol-gated reversal): reversal gated by low vol10: f = z(-ret5) * z(-vol10). Direction +1.
- H4 (turnover-penalized blend): f = 0.5*z(-ret5) + 0.5*z(-turn60mean): persistent
  low-turn component dampens reversal churn -> lower implied turnover at retained IC.
- H5 (falsification arm): if gated/smoothed reversal variants show controlled IC
  <= 0.01 or t < 2 after size/industry/beta controls, and implied turnover stays
  > ~8x with negative 1x-fee backtest, declare short-horizon alpha non-viable net
  of costs and document why.

## Decision rules (pre-registered)
- Keep variant if: RankIC (signed, direction=+1) >= 0.02, NW t >= 3, controlled/residual
  IC >= 0.01, implied turnover materially < 17x.
- Final factor = best {IC x turnover tradeoff}; must run /tools/backtest.py 0x/1x/2x.
- Never flip direction; honest insufficient/opposes allowed.

## Experiment log
(appended below as runs complete)
