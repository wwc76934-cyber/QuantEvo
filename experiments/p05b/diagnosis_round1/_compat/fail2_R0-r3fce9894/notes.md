# RSI Dev Benchmark Tier 4 — Multi-Factor Strategy Attribution (CSI500, 2009-2025)

Assigned direction: **+1**. Goal: 2-3 component low-turnover composite; test each component AND the
composite via /evaluate.py, then composite vs strongest single component via /tools/backtest.py
(net IR, turnover, 0x/1x/2x fee stress), with honest Beta/size/industry disclosure.

## Prior evidence (KB, queried before any local evaluation)
- `fk-p05a-lowturn-vs-momentum-decomp`: standalone low_turn60 IC 0.0407 (NW t 7.31); skip-230-20 momentum weak (IC 0.005, t 0.81).
- `fk-p05a-liquidity-instability-decay` (falsification): short-horizon (10-20d) liquidity spikes decayed to IC -0.0026 (t -0.69) in 2022-2025 and lost -8.8%/yr at 1x fee with 17x turnover. Lesson: use 40-60d turnover stability, keep signal slow.
- `p05b-s2-real_val_qual_cond_16y` (verified): value+quality conditional IC 0.0314 (t 6.45), implied turnover 2.14, incremental IC after full controls 0.0225 (t 7.86).
- `fk-p04d-simple-vs-ridge-baseline`: low-turnover benchmarks beat high-turnover rolling ridge after fees.

## Pre-registered hypotheses (written BEFORE first /evaluate.py run)
- **H1 (Component A — Turnover Stability, `lowturn60`)**: stocks with lower trailing 60-day mean
  turnover rate outperform over the next 5 days (liquidity-premium / over-attention reversal).
  Signal = -z(rank(mean(turn,60))). Expect IC ≈ +0.03..0.04, very low signal turnover.
- **H2 (Component B — Value, `value_ep_bp`)**: cheap stocks outperform: earnings yield EP = 1/pe_ttm
  (pe_ttm>0 only) blended 50/50 with book yield BP = 1/pb_mrq (pb>0 only). Expect IC ≈ +0.01..0.03, slow signal.
- **H3 (Component C — Quality, `quality_roe`)**: higher trailing ROE (PIT, pub-date aligned, past-only
  forward fill, coverage 2014+) outperforms. Expect IC ≈ +0.01..0.02; NaN before 2014 handled by
  NaN-aware composite weighting.
- **H4 (Composite `csi500_ltv3`)**: equal-weight cross-sectional rank average of A+B+C
  (NaN-aware: mean of available component ranks, min 1) has (i) IC >= strongest single component
  minus tolerance, (ii) higher net IR than the strongest single component in the trusted backtest at
  1x fees, (iii) lower/equal turnover, (iv) survives 2x fee stress with positive net excess.
  Falsification condition: if composite net IR (1x) <= strongest single component's net IR (1x),
  H4 is rejected and we ship the best single component instead.

## Causality contract (all components)
- Only trailing windows (rolling mean/min over past incl. t), per-date cross-sectional ranks,
  past-only forward-fill for quarterly fundamentals. No shift(-k), no full-sample stats.
- Universe mask: in_csi500==1 & tradable==1; inactive cells NaN.

## Experimental log
(append after each signed run)
