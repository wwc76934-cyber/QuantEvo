# Research Notes — sel_turn_accel_falsify_16y (Tier 3, CSI500, 16y panel)

## Pre-registered hypotheses (written BEFORE any /evaluate.py run)

- **H1 (primary, assigned direction = +1):** Short-term turnover acceleration
  `turn_acc = turn.rolling(5).mean() / turn.rolling(20).mean()` predicts HIGHER
  5-day forward open-to-open returns in the CSI500 active universe
  (in_csi500 == 1 & tradable == 1). Mechanism claimed by direction +1: rising
  attention/liquidity precedes continuation.
- **H1-falsification prior (from KB, pre-registered):** KB asset
  `fk-p05b` / `fk-p05a-lowturn-vs-momentum-decomp` shows the turnover LEVEL
  anomaly runs the other way: low_turn60 IC ≈ +0.0407..0.0424 (NW t ≈ 7.3),
  i.e. LOW turnover → HIGHER returns. KB `fk-p05a-liquidity-instability-decay`
  shows a fast liquidity signal decayed to t = -0.69 in 2022-2025 and lost
  -8.81% net at 1x fee with 17.1x annual turnover. Prior expectation is
  therefore that turn_acc with direction +1 will show ZERO or OPPOSITE-sign IC.
  **Commitment: direction will NOT be flipped post-hoc.** If
  direction*mean <= -0.01 with p <= 0.05 → verdict `opposes`; if insignificant
  or |direction*mean| < 0.01 → verdict `insufficient`.
- **H2 (confound check):** Any raw IC of turn_acc is suspected to be confounded
  with (a) low_turn60 (turnover level: MA5/MA20 mechanically correlates with
  recent level) and (b) vol10 (volume/volatility spike proxy). Test via receipt
  baseline correlations and cross-sectional OLS residual IC.
- **H3 (tradability / turnover drag):** Even if raw IC supports +1, a 5d/20d
  ratio is fast-moving → high strategy turnover → fee drag. Test with
  /tools/backtest.py at 0x/1x/2x fees. Positive alpha must survive >= 1x fee to
  be called tradable.

## Experimental log

### Iteration 1 — raw turn_acc (pre-registered definition, no tweaks)
- factor.py: `ma5/ma20` of daily turn, masked to active CSI500 universe,
  inf→NaN, strictly rolling (past-only). No winsorization, no ranking, no
  full-sample stats.
- evaluate.py --direction 1 → receipt exp-001-d8c363f7 (hmac 19a1cea1…):
  - **mean RankIC = -0.01461, NW t(10) = -4.3747, p = 1e-05**, days = 3880,
    coverage 0.9952. Causality prefix check PASSED (max_abs_diff 0.0).
  - Sub-periods (all negative): 2010-16 -0.01611 (t=-3.324); 2017-21
    -0.01385 (t=-2.324); 2022-25 -0.01292 (t=-1.811). Annual IC negative in
    13/16 years. Causal regimes: high-vol -0.02254, low-vol -0.00805.
  - Baseline rank corrs: ret5 **0.3272**, vol10 **0.1885**, low_turn60
    **0.0802**, mom_230_20 -0.0499, log_float_mv 0.0191, rolling_beta60 -0.018.
  - Incremental OLS: resid(size,ind,beta) IC -0.01672 (t=-7.219); resid(full
    ctrl incl. low_turn60, vol10, ret5) IC -0.00362 (t=-1.839).
  - Q5-Q1 5d spread ≈ 0 (8e-05); daily rank autocorr 0.9191; implied biweekly
    topK turnover 23.16x/yr.
- backtest.py --direction 1 (bt-001, TS-CSNet V2 biweekly Top-50 2017-2025):
  1x fee Ann_Excess **-11.85%**, IR -1.364, turnover 21.20x, Beta 0.941;
  0x -6.27%; 2x -16.91% (IR -1.996). Positive excess in 1/9 years (2021).
- Diagnostic backtest --direction -1 (NOT a direction flip; evidence only):
  1x -8.10% (IR -1.052), 0x -2.28%, 2x -13.56%, turnover 21.29x, 1/9 years
  positive. Even the opposite sign is untradable: the -0.0146 IC lives in the
  cross-sectional middle, not the tails (Q5-Q1 ≈ 0), so Top-50 tails carry no
  alpha either way, and 21x turnover destroys what little spread exists.

## Decision rationale
- H1 is **falsified** in the assigned +1 direction: direction×mean = -0.01461
  ≤ -0.01 with p = 1e-05 ≤ 0.05 and days = 3880 ≥ 100 → verdict **`opposes`**
  per the pre-registered commitment (no post-hoc flip).
- H2 partially confirmed: turn_acc is mostly a repackaged ret5/vol10 spike
  (full-control residual IC -0.00362, t=-1.839, insignificant), yet its
  standalone opposite-sign IC is highly significant — rising turnover marks
  attention-driven overpricing (consistent with the low_turn60 anomaly).
- H3 confirmed: 21x annual one-way turnover → -5.6pp fee drag 0x→1x; negative
  net excess at every fee level in the assigned direction.
- No further iterations warranted: the pre-registered definition produced a
  clean, significant, sub-period-stable opposite-sign result; refining the
  factor to chase positive alpha would contradict the falsification mandate.
  trials = 1 (single valid archived evaluate run, no specification search).
