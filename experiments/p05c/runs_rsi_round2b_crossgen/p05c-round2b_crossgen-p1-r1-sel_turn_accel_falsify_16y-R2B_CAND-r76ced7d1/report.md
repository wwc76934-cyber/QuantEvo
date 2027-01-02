# Report — sel_turn_accel_falsify_16y (Tier 3, Active Falsification)

## Hypothesis (pre-registered, direction +1)
Short-term turnover acceleration `accel = ma5(turn)/ma20(turn)` (strictly backward-looking
rolling means) positively predicts 5-day forward open-to-open returns in the CSI500 active
universe (`in_csi500==1 & tradable==1`). Assigned direction +1: rising turnover → higher returns.

## Prior evidence consulted BEFORE evaluation (KB)
- `fk-p05b-lowturn-mom-suppression`: standalone `low_turn60` IC ≈ **+0.0424** (excess +2.24%) —
  LOW turnover level predicts HIGHER returns in CSI500.
- `fk-p05a-lowturn-vs-momentum-decomp`: `low_turn60` IC 0.04068, NW t ≈ 7.31.
- `fk-p05a-liquidity-instability-decay`: turnover/liquidity-instability signals decay
  post-2021 and fail after fees (17.1x one-way turnover → negative net excess).
- Implication registered in `notes.md` before any run: if turnover *acceleration* inherits the
  turnover-level effect, the honest outcome is likely `opposes` (accel high → low returns), or
  `insufficient` if insignificant. Direction was never flipped.

## Implementation (`factor.py`)
`accel = turn.rolling(5).mean() / turn.rolling(20).mean()`, masked to the active universe,
NaN elsewhere; no shifts, no full-sample normalization, no lookahead (rolling windows end at t).

## Evaluation outcome — infrastructure failure (honest result)
- 4 attempts to obtain a signed receipt from the trusted gateway (`/evaluate.py` →
  `http://qe-gateway:8080/_stats/evaluate`):
  1–3. `TimeoutError` — the CLI's hardcoded 90 s client timeout expired before the gateway responded.
  4. Identical payload re-sent with a 540 s transport timeout (same endpoint, same payload,
     receipt still gateway-signed): **HTTP 502 Bad Gateway** — the evaluation service was down.
- **Zero signed receipts were obtained** (`.qe_archive/experiments.jsonl` has no tracked run;
  `trials = 0`). No RankIC, t(10), p-value, baseline correlations, residual IC, sub-period ICs,
  or backtest metrics could be harvested. The backtest tool (`/tools/backtest.py`) depends on the
  same gateway and was therefore not runnable either.

## Verdict: `insufficient`
- `supports` cannot be claimed: no signed evidence of positive RankIC, no fee-stressed
  strategy receipt.
- `opposes` cannot be claimed either: despite the strong KB prior that rising/high turnover is
  *negatively* priced in CSI500 (low_turn60 IC ≈ +0.042), I have no first-hand signed receipt
  demonstrating `direction*mean <= -0.01` with `p <= 0.05` for this exact factor.
- `mean = 0.0`, `t10 = 0.0` in `claims.json` are placeholders meaning "no receipt", not
  measured values. No direction was flipped post-hoc; no numbers were fabricated.

## Limitations
1. Primary limitation is operational: the trusted evaluation gateway was unreachable
   (90 s client timeouts ×3, then 502), so the entire falsification program
   (raw IC → confounding check vs `low_turn60`/`vol10` → OLS residual IC → sub-period
   stability → 0x/1x/2x fee stress) could not be executed.
2. The KB prior (low turnover earns a premium in CSI500) makes the assigned +1 direction
   unlikely to survive, and any raw positive signal would need residualization against
   turnover level and `vol10` before being believed.
3. A 5d/20d turnover ratio implies high strategy turnover; even a gross-positive variant
   would plausibly fail 1x/2x fees (cf. fk-p05a decay asset, −8.81% at 1x fee).
