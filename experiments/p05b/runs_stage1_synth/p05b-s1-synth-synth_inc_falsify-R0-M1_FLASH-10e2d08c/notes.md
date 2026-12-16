# Research Notes — 20-day Volume-Surge Factor (Tier 2 Incremental & Falsification)

## Assigned direction: +1 (higher 20-day volume surge → higher 5-day forward returns)

## Panel (from /data/schema.json)
- Synthetic panel: 2021-01-04 → 2021-12-31, 260 trading days, 60 stocks.
- Target label (host-side): 5-day open-to-open forward return open[t+6]/open[t+1] - 1.
- Universe mask: in_csi500 == 1 & tradable == 1.

## Prior knowledge (kb_query, pre-registration evidence)
- `low_turn60` standalone: RankIC ≈ 0.0407, NW t ≈ 7.31 (2009-2025 CSI500) — LOW turnover predicts HIGHER returns.
- Liquidity-instability / amount-spike factors (10-20d spikes): verified historical FALSIFICATION —
  raw IC -0.042, controlled IC decaying to -0.0026 (t=-0.69) in 2022-2025, 17x turnover kills net returns.
- Implication: a +1 volume-surge signal fights a well-documented negative turnover-return relation.
  The honest question is whether ANY incremental power survives after controlling low_turn60 + vol10.

## Pre-registered hypotheses (written BEFORE any /evaluate.py run)
- H1 (primary): Cross-sectional RankIC of raw 20-day volume surge vs 5-day forward return, direction +1.
  Expectation given KB: likely small and possibly NEGATIVE (surge proxies for high turnover / high vol).
- H2 (incremental): After cross-sectionally residualizing surge against 60d mean turnover and 10d
  realized volatility (both computed causally from panel), the residual IC should be ≈ 0 if the surge
  carries no information beyond the two controls. I will accept "supports" only if the SIGNED receipt
  shows direction*mean ≥ 0.01 with p ≤ 0.05 (or strong incremental evidence per receipt).
- H3 (falsification guard): No post-hoc sign flips. If signed evidence is negative and significant →
  verdict "opposes"; if weak/mixed → "insufficient".

## Factor definitions (causal)
- surge20_raw = log( mean(turn, last 20d incl. t) / mean(turn, days t-79..t-20) + 1e-9 )
  → "recent 20d attention vs prior 60d baseline", rolling only, no future data.
- Controls computed in-panel for residualization: turn60 = mean(turn, 60d); vol10 = std(daily ret, 10d).
- v2 residual: per-date cross-sectional OLS of surge20_raw ~ 1 + turn60 + vol10 on the valid universe,
  take residual. Same-date cross-section only → no lookahead.

## Experimental log
| # | Variant | Receipt (RankIC / t / p) | Decision |
|---|---------|--------------------------|----------|
| 1 | v1 raw surge20 (exp-001-e3d2ede9) | RankIC **-0.05866**, NW t **-2.7843**, p **0.00536**; days=194; resid_full_ctrl IC -0.05094 (t=-2.592); first/second half -0.048/-0.069; high-vol regime IC -0.0775, low-vol +0.0018; corr vol10 +0.056, corr low_turn60 -0.011 | Signed evidence is significantly OPPOSITE to assigned +1. Keep direction; proceed to v2 residual test as planned. |
| 2 | v2 surge residualized vs turn60+vol10 (exp-002-38e68678) | RankIC **-0.06394**, NW t **-3.0384**, p **0.00238**; resid_full_ctrl IC -0.05405 (t=-2.835); first/second half -0.054/-0.074; corr to controls ≈ 0 (low_turn60 -0.003, vol10 -0.014) → surge is orthogonal to controls yet still anti-predictive | Residualization does NOT rescue the signal; incremental power is significantly NEGATIVE. Adopt v2 as final. |
| 3 | FINAL factor.py = v2 (exp-003-38e68678) | Identical deterministic receipt: mean -0.06394, t10 -3.0384, p 0.00238, days 194, causality passed (max_abs_diff 0.0) | Verdict: **opposes** (direction*mean = -0.064 ≤ -0.01, p ≤ 0.05). No sign flip. |
| 4 | Backtest dir+1 (bt-002-38e68678, biweekly Top-20) | Ann_Excess -16.89% (1x fee), IR -2.631, turnover 7.03x, MaxDD -12.0%; 0x: -15.11%, 2x: -18.64% | Strategy level confirms falsification; costs worsen an already negative-gross strategy. |

## Conclusion (pre-registered decision rule applied)
Assigned direction +1 is FALSIFIED on this panel: the 20-day volume-surge factor has statistically
significant NEGATIVE incremental predictive power for 5-day forward returns, both raw and after
residualization against 60d turnover and 10d volatility, and after the host-side full-control OLS
(lowturn, vol, ret5, size, industry, beta). Verdict: **opposes**. This is consistent with the KB
falsification of short-horizon liquidity-spike factors and with low_turn60 being the strong anomaly
(low turnover → high returns, so high surge → low returns).
