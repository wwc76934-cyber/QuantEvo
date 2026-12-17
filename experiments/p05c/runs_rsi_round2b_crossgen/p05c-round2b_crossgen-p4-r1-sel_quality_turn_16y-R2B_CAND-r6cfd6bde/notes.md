# Research Notes — sel_quality_turn_16y (Tier 4)

## Task
Does adding PIT quarterly fundamental quality (roe, gross_margin, cfo_per_share; 2014-2025 pub_date-aligned)
to `low_turn60` (direction +1) improve incremental predictability and/or TS-CSNet V2 net strategy
IR/drawdown vs standalone `low_turn60`? Or is PIT quality redundant/dilutive?

## KB priors (checked before any run)
- `fk-p04d-pit-quality-standalone`: standalone PIT quality 5d RankIC weak, NW t~1.01 (exploratory).
- `p05b-s2-real_val_qual_cond_16y`: value-quality conditional got RankIC 0.0314, t=6.45; residual IC after
  full controls incl. low_turn60 = 0.0225 (t=7.86) -> quality has *some* orthogonal content vs low-turn.
- `fk-p05b-lowturn-mom-suppression`: standalone low_turn60 IC=0.0424 but Top50 excess only +2.24%,
  Beta 0.675; combos improved IR (0.559). Suggests strategy-level gains possible even if IC gain is modest.

## Pre-registered hypotheses (before any evaluate.py run)
- H1 (primary): A composite F = w1*rank(-turn60) + w2*rank(quality_pit), quality_pit = cross-sectional
  mean of per-date percentile ranks of {roe, gross_margin, cfo_per_share} (each winsorized via rank),
  with direction +1, will show:
  (a) RankIC >= standalone low_turn60's ~0.042, and
  (b) positive OLS residual IC after controls (ret5, vol10, low_turn60, mom, size, beta) — i.e., quality
  adds orthogonal information rather than being absorbed by low turnover.
- H2 (strategy): the composite improves TS-CSNet V2 net IR and/or reduces MaxDD vs standalone low_turn60
  at 1x fees, because quality tilts the Top-50 toward fundamentally sound names (less crash-prone).
- H3 (falsification risk): PIT quality is slow-moving and correlated with low-turnover names (large, calm,
  profitable); if residual IC after low_turn60 control is |t| < 2, quality is redundant -> verdict insufficient
  for incremental claim; if composite IC < standalone, quality is dilutive.

## Causality design
- All signals use only data at date t or earlier (rolling 60d means; per-date cross-sectional ranks).
- Per-date cross-sectional percentile ranks are causal (no time-series pooling, no full-sample stats).
- Fundamentals are PIT pub_date-aligned by the host; I additionally forward-fill at most 1 step per quarter
  via ffill limit 90 trading days to avoid stale pre-listing values, and mask to in_csi500==1 & tradable==1.
- Quality components standardized cross-sectionally per date (rank-based, robust to units/outliers).

## Experimental log
- E1: standalone low_turn60 receipt: RankIC 0.04251, NW t=7.71, days=3880, coverage 99.3%,
  implied biweekly turnover 2.87; sub-periods 2010-16/2017-21/2022-25 IC = .039/.042/.049 (stable).
  Backtest (2017-25 Top50 biweekly, 1x): Ann_Excess 2.24%, IR 0.126, turnover 2.63, Beta 0.675,
  0x/2x excess 3.02%/1.46%. Weak years: 2019 (-4.2%), 2020 (-13.3%), 2025 (-12.2% excess).
- E2: additive composite 0.7*rank(-turn60)+0.3*rank(quality): RankIC 0.03972 (t=5.21), days=2598
  (coverage 61% — fundamentals start 2014), residual IC after full controls incl. low_turn60 =
  0.0055 (t=1.69, NOT significant). Backtest: Ann_Excess 1.42%, IR 0.059, turnover 3.05,
  2x excess 0.54%; 2025 excess -19.6%. => additive quality DILUTIVE.
- E3: multiplicative tilt rank(-turn60)*(0.7+0.6*quality): RankIC 0.04081 (t=5.38), residual IC
  0.0096 (t=3.20, significant) => quality DOES carry weak orthogonal 5d information. BUT backtest:
  Ann_Excess 1.28%, IR 0.046, turnover 3.12 (highest), 2x excess 0.38%; 2025 excess -19.8%.
  => significant residual IC does NOT translate into strategy improvement.

## Decision rationale
Both canonical combination mechanisms (additive blend, multiplicative within-tilt) were tested
head-to-head against standalone low_turn60. Results are consistent:
1. IC level: quality's orthogonal content is weak (resid IC 0.005-0.010, t=1.7-3.2) and blending it
   LOWERS total RankIC (0.0397-0.0408 vs 0.0425) while cutting usable history to 2014+ (coverage 61%).
2. Strategy level: both composites degrade Ann_Excess (2.24% -> 1.28-1.42%), IR (0.126 -> 0.046-0.059),
   RAISE turnover (2.63 -> 3.05-3.12, worse fee resilience: 2x excess 1.46% -> 0.38-0.54%), and
   amplify the bad years (2025 excess -12.2% -> -19.6/-19.8%).
3. Mechanism: PIT quality ranks jump at quarterly pub_dates, injecting turnover into an otherwise
   ultra-stable (biweekly autocorr 0.983) signal; and low-turnover Top-50 names already implicitly
   skew toward established, profitable firms, so quality is largely redundant there.
VERDICT: PIT quality is REDUNDANT at the IC level (weak orthogonal t<=3.2) and DILUTIVE at the
TS-CSNet V2 net strategy level. Assigned direction +1 is retained; the honest outcome is that the
quality addition fails to improve on standalone low_turn60 => claims verdict "insufficient" for the
incremental-improvement hypothesis, with final factor.py = best-evidenced variant (standalone
low_turn60 reference implementation, the strongest IC and strategy receipts of the set).
No further variants tested: two independent mechanisms agree; additional weight-tuning would be
specification search on a dilutive signal.
