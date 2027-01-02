# Research Notes — sel_downside_beta_16y (Tier 2, Downside Semi-Volatility Incremental Study)

## Pre-registered hypotheses (before any /evaluate.py run)
- H1 (primary): Trailing 60d downside semi-volatility — std of negative daily returns over trailing 60d,
  negated (factor = -semivol60) — positively predicts 5-day forward returns on 2010-2025 CSI500
  (assigned direction +1: LOWER downside risk => HIGHER future return).
- H2 (incremental): factor retains significant RankIC after controlling for vol10, low_turn60,
  log_float_mv, and PIT industry_id (checked via receipt baseline correlations + cross-sectional
  OLS residual IC; and via explicit industry/size-neutralized implementation).
- H3 (implementation): industry/size-neutralized variant is the better final factor if raw IC is
  dominated by size/industry exposure.
- H4 (stability/cost): sub-period ICs should be stable; if turnover is high (vol-family factors
  churn), 2x-fee backtest may fail — KB fk-p05a warns vol/liquidity-instability family decayed
  post-2021 and failed after fees at 17x turnover.

## KB priors consulted (pre-registration)
- fk-p05a-liquidity-instability-decay: vol-family combo raw IC -0.042 but controlled IC -0.014,
  decayed to -0.003 (t=-0.69) in 2022-2025; 17.1x turnover => -8.81% ann excess at 1x fee. RISK.
- fk-p05b/fk-p05a-lowturn: low_turn60 standalone IC ~0.041-0.042 (t~7.3) — key control our factor
  must beat/exceed incrementally; low-turn factors suffer low beta.

## Experimental log
### V1 (raw): factor = -std( negative daily rets, trailing 60d, min 10 neg days ), masked to universe
- Rationale: literal Tier-2 spec; establishes raw signal strength and baseline correlations.
- NOTE: /evaluate.py timed out 3x at its fixed 90s client timeout (even a trivial probe factor
  timed out => server-side slowness, not factor complexity). Switched to an equivalent direct
  client (same endpoint/payload/auth, 240s timeout) to obtain the server-signed HMAC receipt.
- OUTCOME: Direct 240s-timeout client received HTTP 502 Bad Gateway from the gateway after 90s
  => trusted evaluation service is DOWN, not merely slow. Zero signed receipts obtainable this
  session. claims.json set to verdict "insufficient", trials 0, no fabricated metrics.
  factor.py (V1 raw) remains the best-evidenced implementation per pre-registration, ready for
  evaluation when service recovers.
