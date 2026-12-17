# Research Notes — sel_quality_turn_16y (Tier 4, PIT Quality x Low-Turnover Complementarity)

## Assigned direction: +1 (higher factor value => higher expected 5d return)

## Pre-registered hypotheses (before any /evaluate.py run)

- H1 (primary): A composite of `low_turn60` (direction +1) with PIT quarterly quality
  (`roe`, `gross_margin`, `cfo_per_share`, pub_date-aligned, 2014-2025) has
  RankIC >= standalone low_turn60 (~0.041 per KB) and positive residual IC after
  size/industry/beta/vol/ret5/low_turn60 controls.
- H2 (mechanism): Quality should act as a *tilt within* cheap-turnover names: low-turnover
  stocks with improving/high quality are less likely to be "value traps / deteriorating
  firms in quiet names". Test via composite vs pure lowturn residual IC and head-to-head
  TS-CSNet V2 backtest (Ann_Excess, IR, MaxDD at 0x/1x/2x fees).
- H3 (falsification branch): PIT quality is quarterly, stale, and weak standalone
  (KB: t~1.01 at 5d). If composite IC < standalone lowturn IC, or backtest IR/drawdown
  degrade, conclude quality is redundant/dilutive -> final factor reverts to best
  low-turnover implementation and verdict = insufficient/opposes accordingly.
- H4 (robustness): Sub-period stability 2014-2025 (quality only exists 2014+); pre-2014
  factor must gracefully fall back to pure lowturn (no NaN blowup, no lookahead).

## KB priors consulted (before experiments)
- fk-p05b-lowturn-mom-suppression: standalone low_turn60 IC 0.04237, excess +2.24%, Beta 0.675.
- fk-p05a-lowturn-vs-momentum-decomp: standalone low_turn60 IC 0.04068, NW t 7.31; adding
  momentum *lowered* IC to 0.02711 (dilution precedent for composites).
- fk-p04d-pit-quality-standalone: PIT quality standalone 5d t ~ 1.01 (weak).
- p05b-s2-real_val_qual_cond_16y: value+quality conditional resid IC after full controls
  (incl. low_turn60) 0.02247, t 7.86 — quality carries *some* orthogonal signal.
- fk-p05a-liquidity-instability-decay: complex liquidity combos decay post-2021, fail fees.

## Experimental log

### E1 — composite v1: 0.65*lowturn60_rank + 0.35*quality_rank (quality = smoothed cross-sectional rank of roe/gross_margin/cfo_per_share, 60d trailing mean of daily ranks; pre-2014 fallback = pure lowturn)
- Status: PENDING
