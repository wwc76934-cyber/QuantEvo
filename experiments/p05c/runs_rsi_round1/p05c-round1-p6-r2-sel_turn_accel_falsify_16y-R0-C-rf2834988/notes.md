# Research Notes: sel_turn_accel_falsify_16y (Tier 3, direction +1)

## Pre-registered hypotheses (BEFORE any /evaluate.py run)

**H1 (primary, assigned direction +1):** Short-term turnover acceleration
`acc = turn.rolling(5).mean() / turn.rolling(20).mean()` computed strictly on past data,
masked to CSI500 & tradable universe, positively predicts 5-day forward open-to-open
returns (rising turnover => attention/momentum continuation => HIGHER returns).

**H0 (falsification competing hypothesis):** Any raw positive IC of `acc` is NOT
incremental alpha but a proxy for known controls:
- `low_turn60` (low-turnover liquidity premium): stocks with rising turn5/turn20 tend to
  be ones whose 60d turnover was low => sign confound possible.
- `vol10` (short-term reversal/volatility): turnover spikes co-occur with volatility spikes.
- `ret5`: turnover acceleration co-occurs with recent price moves.

**H2 (cost falsification):** Even if IC survives controls, acceleration is a fast-moving
signal; implied turnover likely high. Predict: net excess return degrades materially from
0x -> 1x -> 2x fees, possibly turning negative (cf. KB fk-p05a: liquidity-instability
factor, 17.1x turnover, -8.8% net at 1x fee).

**H3 (regime decay):** KB evidence (fk-p05a) shows turnover-based signals decayed
monotonically post-2021. Predict: sub-period IC weakest in 2022-2025.

## Decision rules (pre-registered)
- Never flip direction. Verdict `supports` only if direction*mean >= 0.01, p <= 0.05,
  days >= 100 AND incremental (control-residualized) evidence remains consistent.
- If raw IC significant but full-control residual IC insignificant (|t| < ~2) => verdict
  `insufficient` (confounded, not tradable alpha).
- If direction*mean <= -0.01 with p <= 0.05 => honest `opposes`.
- Backtest 0x/1x/2x fee stress decides tradability regardless of IC sign.

## Experimental log

### Iteration 0 — baseline factor v1
- Factor: `acc = ma5(turn)/ma20(turn)`, min_periods full window, NaN outside
  (in_csi500==1 & tradable==1). Direction +1.
- KB priors loaded: fb107722 (prior same-task study: raw IC +0.0444 t=7.29, but
  full-control residual IC +0.0037 t=1.88 => likely confounded); fk-p05a (turnover
  signals decay post-2021, fee-fragile).
- Result (receipt exp-001-88be0f48, status ok, causality passed, days=3880, coverage 0.939):
  * mean RankIC = **-0.01474**, NW t(10) = **-4.35**, p = 1e-5  => SIGNIFICANT OPPOSITE-SIGN vs assigned +1.
  * Sub-periods all negative: 2010-16 -0.0161 (t=-3.22) | 2017-21 -0.0145 (t=-2.42) | 2022-25 -0.0127 (t=-1.78). Annual IC negative in 13/16 years.
  * Causal regimes: high-vol IC -0.0225, low-vol IC -0.0083 (opposite sign stronger in high-vol).
  * Baseline corrs: ret5 +0.330, vol10 +0.190, low_turn60 +0.081 => acceleration co-moves with recent winners & vol spikes.
  * Incremental OLS: resid(size,ind,beta) IC -0.0168 (t=-7.26) still opposite-sign; resid(full ctrl: lowturn,vol,ret5,size,ind) IC **-0.00322 (t=-1.62)** => opposite-sign effect largely absorbed by known controls, residual not significant.
  * implied_biweekly_topK_ann_turnover = **23.03x** => severe fee drag expected (H2 confirmed direction).
- Interpretation: assigned H1 (rising turnover => higher returns) is contradicted. Evidence supports the reverse (turnover spike => underperformance, classic over-attention/lottery effect). But per pre-registered rule, must check tradability + robustness before verdict.

### Iteration 1 — cost stress backtest (direction +1 as assigned, no post-hoc flip)
- Receipt bt-001-88be0f48 (TS-CSNet V2 biweekly Top-50, 2017-2025, direction +1):
  * Ann_Excess: **-6.07% (0x fee) / -11.66% (1x) / -16.74% (2x)**; IR(1x) = -1.34; Ann_OneWay_Turnover = 21.2x.
  * Negative excess in 8/9 years (only 2021 positive, +7.7%). ExPost_Beta ~0.94.
  * Fee slope: each 1x fee step costs ~5.1-5.6%/yr at this turnover. Even the REVERSE direction would only be ~+6.1% gross, ~+0.5% at 1x, negative at 2x => not tradable either way. H2 confirmed.

### Iteration 2 — robustness variant v2 (turn5/turn60, slower baseline)
- Purpose: confirm opposite sign is not an artifact of the exact 5/20 window choice.
- Receipt exp-003-5920314f: mean RankIC **-0.02996** (t=-7.42, p~0), negative in ALL 16 years;
  sub-periods -0.0337/-0.0266/-0.0278; full-control residual IC **-0.01244 (t=-5.07)** —
  opposite sign SURVIVES full controls with the slower baseline (unlike 5/20 whose residual
  was -0.0032, t=-1.62). Confirms: rising short-term turnover vs longer baseline predicts
  LOWER 5d returns in CSI500. Assigned +1 hypothesis is falsified, not window-dependent.

## Final decision
- Verdict: **opposes**. direction(=+1) * mean = -0.01474 <= -0.01 and p = 1e-5 <= 0.05, per contract.
- factor.py restored to assigned v1 (ma5/ma20); claims.json matches receipt exp-001-88be0f48.
- Honest caveats kept: (a) for 5/20, full-control residual IC -0.0032 (t=-1.62) not significant =>
  much of the raw opposite-sign effect overlaps known ret5/vol10/low_turn60 effects, though the
  5/60 variant's residual IS significant (t=-5.07); (b) neither direction is tradable after fees
  (21-23x implied turnover); (c) no post-hoc direction flip was made.
