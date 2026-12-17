# Research Notes — sel_turn_accel_falsify_16y (Tier 3)

## Pre-registered hypotheses (written BEFORE any /evaluate.py run)

**H1 (assigned, direction +1):** Short-term turnover acceleration
`ACC = turn.rolling(5).mean() / turn.rolling(20).mean()`
positively predicts 5-day open-to-open forward returns in CSI500
(direction +1: rising turnover → HIGHER returns).

**H0 / falsification priors (from KB, stated in advance):**
- fk-p05b / fk-p05a: `low_turn60` standalone IC ≈ +0.042 (t≈7.3) — LOW turnover predicts HIGHER
  returns. H1 is the opposite-sign mechanism, so I expect `direction*mean < 0`.
- fk-p05a: liquidity-instability combos decayed monotonically post-2021 (2022-25 t≈-0.69)
  and 17x one-way turnover destroyed net excess after fees.
- Prediction: ACC will show (a) negative signed IC vs direction +1, (b) strong negative
  correlation with `low_turn60` (confounding), (c) positive correlation with `vol10`
  (volatility burst confounding), (d) heavy turnover drag in backtest fee stress.

**Decision rule (pre-registered, no post-hoc direction flips):**
- verdict = `supports` only if days>=100, direction*mean >= +0.01, p<=0.05 (or strong
  residual/incremental evidence consistent with H1).
- verdict = `opposes` if direction*mean <= -0.01 and p<=0.05 (significant OPPOSITE sign).
- otherwise `insufficient`.
- I will NOT flip direction. If opposite-sign significance appears, report `opposes`.

## Experimental log

### Iteration 0 — implementation
- factor.py: ACC = MA5(turn)/MA20(turn) on turn masked to (in_csi500==1 & tradable==1);
  rolling windows use only past data (strictly causal); NaN outside active universe.
- No full-sample normalization, no shifts.

### Eval 1 — raw ACC, direction +1 (exp-001-3ae59e1e, sha 3ae59e1e)
- mean RankIC -0.01478, NW t10 -4.4229, p 1e-05, days 3880, coverage 0.9874.
- direction*mean = -0.01478 <= -0.01 and p <= 0.05 → pre-registered `opposes` threshold MET.
- Sub-periods all negative: -0.01656 (t -3.415) / -0.01375 (t -2.306) / -0.01296 (t -1.813).
- Corrs: ret5 +0.3273, vol10 +0.1879, low_turn60 +0.0809. Full-ctrl resid IC -0.00359 (t -1.83).
- Implied biweekly TopK turnover 23.14x; high-vol regime IC -0.02268 vs low-vol -0.00825.

### Backtest — direction +1 (bt-001-3ae59e1e)
- Ann_Excess: 0x -5.98%, 1x -11.58% (IR -1.329), 2x -16.67% (IR -1.9622).
- One-way turnover 21.21x/yr, ExPost_Beta 0.9411; negative excess in 7/9 years.
- Even 0x loses → directional failure, fees triple the loss.

### Eval 2 — controlled variant (exp-002-ac6f6f9a, sha ac6f6f9a)
- ACC residualized daily vs rank(ret5), rank(vol10), rank(low_turn60); causality passed.
- mean RankIC -0.00214, t -0.8143, p 0.415 → NO signal in either direction after controls.
- First attempt (stack-based OLS) errored (WorkerExecutionError, index alignment);
  rewritten with per-date numpy lstsq — logged as an implementation retry, not a
  direction change.

### Decision rationale
- Direction +1 never flipped. Raw ACC shows significant OPPOSITE-sign IC → verdict
  `opposes` per pre-registered rule. Controlled eval proves confounding (no residual
  alpha), backtest proves turnover drag + directional loss. Final factor.py = raw ACC
  (matches claims.json mean/t10 from exp-001 receipt).

### Final verification — exp-003-3ae59e1e (re-run of final factor.py)
- Identical statistics to exp-001: mean RankIC -0.01478, t10 -4.4229, p 1e-05,
  sha 3ae59e1e7306c822, causality passed. claims.json mean/t10 match this receipt.
- trials = 3 valid archived evaluate runs (exp-001 raw, exp-002 controlled, exp-003 final).

### Planned controls (completed)
- Baseline correlations + host-side residual ICs read from exp-001 receipt.
- Explicit controlled variant evaluated (exp-002).
- Fee stress 0x/1x/2x obtained (bt-001).
