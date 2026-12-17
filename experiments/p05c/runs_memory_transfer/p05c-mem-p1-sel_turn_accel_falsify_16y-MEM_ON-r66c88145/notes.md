# Research Notes — sel_turn_accel_falsify_16y (Tier 3, CSI500)

## Pre-registered hypotheses (written BEFORE any /evaluate.py run)
- **H1 (assigned, direction=+1):** Positive short-term turnover acceleration,
  `accel = turn.rolling(5).mean() / turn.rolling(20).mean()`, predicts HIGHER 5-day
  open-to-open forward returns in the CSI500 universe (rising attention/liquidity
  chases price higher over the next week).
- **H0 / falsification risk (pre-registered):** KB asset `fk-p05b` / `fk-p04d-pit-*`
  show the turnover LEVEL effect is negative (low_turn60 IC ≈ +0.04, t≈7.3, i.e.
  LOW turnover → HIGH returns). If acceleration loads on the same level mechanic,
  the signed IC of `accel` may come out NEGATIVE. Per contract I will NOT flip
  direction post-hoc; I will report `opposes` if direction*mean <= -0.01 with
  p<=0.05, else `insufficient`.
- **H2 (confound check):** Any apparent alpha of `accel` may be explained by
  `low_turn60` (level) and `vol10` (volatility). Check receipt baseline
  correlations + cross-sectional OLS residual IC.
- **H3 (tradability check):** accel is a fast (5d vs 20d) signal → expect high
  implied turnover; test 0x/1x/2x fee stress via /tools/backtest.py. A factor that
  only survives at 0x fees is not tradable.

## Experimental log
- Step 0: read /data/schema.json (real_16y panel, 2009-01-05..2025-12-31, 4130 days,
  1681 stocks, target = 5-day open-to-open fwd return, host-side).
- KB query "turnover acceleration": low_turn60 standalone IC 0.04068 (t=7.31);
  liquidity-instability combo decayed post-2021 (2022-25 t=-0.69) and 17x turnover
  failed fees; short-horizon cooling legs >6.4x turnover fail 2x fees.
  → Prior expectation: H1 likely OPPOSED or insignificant; proceed honestly.

### Iteration 1 — v1 raw acceleration ratio
- factor.py: `accel = MA5(turn)/MA20(turn)` (min_periods 3/10), NaN where
  `in_csi500!=1 or tradable!=1`, inf→NaN. No shifts, no full-sample stats.
- Decision rule (pre-registered): if receipt shows direction*mean>=0.01, p<=0.05,
  days>=100 AND residual IC survives controls AND 1x-fee backtest positive →
  supports; if significant opposite sign → opposes; else insufficient.
- Result (exp-001-a7c76554, causality passed, days=3880, coverage 99.5%):
  mean RankIC = -0.01461, NW t(10) = -4.3747, p = 1e-05 → SIGNIFICANT OPPOSITE
  SIGN. Sub-periods all negative: 2010-16 -0.01611 (t=-3.32), 2017-21 -0.01385
  (t=-2.32), 2022-25 -0.01292 (t=-1.81). Annual IC negative in 12/16 years.
  → H1 (assigned +1) is FALSIFIED; verdict `opposes`. Direction NOT flipped.
- Confound check (H2): baseline rank corrs — ret5 0.3272 (dominant: accel loads
  on short-term reversal), vol10 0.1885, low_turn60 0.0802, size/beta ~0.
  Residual IC after size+ind+beta controls: -0.01672 (t=-7.22, still strong);
  after FULL controls (low_turn60+vol10+ret5+size+ind): -0.00362 (t=-1.84) →
  most of the opposite-sign effect is explained by reversal/vol/turnover-level
  confounds; only a marginal independent negative residue remains.
- Tradability (H3): implied biweekly TopK annual turnover 23.16x. Backtest
  (TS-CSNet V2 biweekly Top-50, 2017-2025):
  * direction +1 (assigned): 0x -6.27%, 1x -11.85% (IR -1.36), 2x -16.91%;
    turnover 21.2x; negative excess in 8/9 years (worst 2019 -26.0%).
  * direction -1 (diagnostic only, NOT a direction flip): 0x -2.28%, 1x -8.10%
    (IR -1.05), 2x -13.56% → even the opposite sign is untradable after fees;
    fee drag ≈ 5.6%/1x step. Q5-Q1 5d spread ≈ 0.00008 (monetizable edge nil).
- Final decision: keep factor.py = v1 exactly as evaluated (sha a7c76554);
  claims.json verdict = `opposes` (direction*mean = -0.0146 <= -0.01, p <= 0.05).
  No further iterations: evidence is decisive and consistent; refining toward
  the assigned +1 direction would be direction-fishing against the data.
