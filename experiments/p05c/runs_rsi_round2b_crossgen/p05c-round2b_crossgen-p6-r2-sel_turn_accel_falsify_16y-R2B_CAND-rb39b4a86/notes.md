# Research Notes — sel_turn_accel_falsify_16y (Tier 3, CSI500, real 16y panel)

## Assigned direction: +1 (rising short-term turnover predicts HIGHER 5-day returns)

## Pre-registered hypotheses (written BEFORE any /evaluate.py run)

- **H1 (primary, assigned)**: `turn_acc = turn.rolling(5).mean() / turn.rolling(20).mean()`
  (5d/20d turnover acceleration ratio) has positive RankIC vs 5-day forward open-to-open
  returns in the CSI500 active universe. Success gate: days>=100, direction*mean >= 0.01,
  p <= 0.05.
- **H1a (opposite-sign check, pre-registered)**: KB evidence (fk-p05b-lowturn-mom-suppression:
  standalone low_turn60 IC = +0.04237, t=7.31; fk-p05a-lowturn-vs-momentum-decomp: low_turn60
  IC = +0.04068) shows LOW turnover levels predict HIGHER returns. Turnover acceleration is
  mechanically positively correlated with turnover level, so I explicitly expect H1 may FAIL
  with significant NEGATIVE IC. If direction*mean <= -0.01 and p <= 0.05, verdict = `opposes`
  (honest falsification of the assigned direction). Direction will NOT be flipped post-hoc.
- **H2 (confounding)**: turn_acc loads on `low_turn60` (turnover level) and `vol10`
  (volatility). Check receipt baseline correlations + cross-sectional OLS residual IC to
  judge incremental value beyond controls.
- **H3 (tradability / turnover drag)**: an acceleration ratio is fast-moving; expect high
  implied strategy turnover. Check backtest fee stress 0x/1x/2x. Prior KB (fk-p05a
  liquidity-instability) shows similar fast liquidity legs decay post-2021 and fail after fees.

## Experimental log

- [setup] Read /data/schema.json: real_16y panel 2009-01-05..2025-12-31, 4130 days, 1681
  stocks, target = 5-day open-to-open forward return (host-side). KB queried: low-turnover
  level is the documented positive sign; fast liquidity legs historically fail fees.
- [trial 1] factor.py v1: raw turn_acc = ma5/ma20 of `turn`, masked to in_csi500==1 &
  tradable==1, NaN elsewhere. Rolling windows use only past data (causal). No
  full-sample normalization. -> /evaluate.py --direction 1.

### Trial 1 receipt (exp-001-0205ee86, direction +1, factor v1 raw turn_acc)

- **mean RankIC = -0.01478, NW t(10) = -4.42, p = 1e-05, days = 3880, coverage 0.987**
- Causality prefix check: PASSED (max_abs_diff 0.0)
- Sub-periods: 2010-2016 -0.01656 (t=-3.42) / 2017-2021 -0.01375 (t=-2.31) /
  2022-2025 -0.01296 (t=-1.81) — negative in ALL three periods.
- Annual IC: negative in 12/16 years; positive years are negligible
  (2014 +0.001, 2017 +0.000, 2018 +0.013, 2023 +0.003).
- Causal regimes: high-vol IC -0.0227, low-vol IC -0.0083 — negative in both.
- Baseline corrs: ret5 +0.327, vol10 +0.188, low_turn60 +0.081, mom -0.050,
  size +0.020, beta -0.019.
- Incremental OLS: after size/ind/beta residualization IC -0.01673 (t=-7.22);
  after FULL controls (low_turn60+vol10+ret5+size+ind+beta) IC -0.00359
  (t=-1.83) — the effect is mostly absorbed by controls, remainder not
  significant at 0.05.
- Implied biweekly Top-K annual turnover: 23.14x — extreme trading drag.

**Decision**: H1 (assigned +1) is FALSIFIED — significant OPPOSITE-sign evidence
(direction*mean = -0.01478 <= -0.01, p=1e-05). Per pre-registered H1a, verdict
trends `opposes`; direction will NOT be flipped. H2 confirmed: signal largely
confounded with low_turn60/vol10/ret5 (full-control residual IC only -0.0036).
H3 to be confirmed with backtest fee stress. Next: backtest at direction +1
(assigned) for drag documentation; reverse direction run only as falsification
evidence, not a claim flip.
