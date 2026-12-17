# Research Notes: sel_causal_regime_mom_16y (Tier 3)

## Pre-registered hypotheses (written BEFORE any /evaluate.py run)
Assigned direction: +1. Factor family: medium-term skip momentum `mom = close.shift(20)/close.shift(120) - 1`.

- **H1 (baseline)**: Unconditional mom has weak positive RankIC (KB prior: 230/20 skip-mom IC≈0.005, t≈0.81; residual t≈4.08 vs low_turn60 controls).
- **H2 (causal regime gating)**: Momentum works better in LOW market-vol regimes and is attenuated/absent in HIGH-vol regimes. A strictly causal regime classifier — rolling 252d std of the cross-sectional mean daily return, compared against its own EXPANDING past median (no full-sample stats) — can gate/blend mom to improve RankIC and incremental residual IC vs unconditional.
- **H3 (backtest)**: Causally gated/blended mom improves Ann_Excess and IR vs unconditional in TS-CSNet V2 biweekly backtest, without excessive turnover.

## Strictly causal regime definition (no lookahead)
- mkt_ret_t = mean over active universe (in_csi500==1 & tradable==1) of close_t/close_{t-1}-1.
- vol252_t = rolling 252d std of mkt_ret (min_periods=126), uses data ≤ t only.
- regime weight w_t: expanding median of vol252 up to t-1 (shifted 1d to avoid same-day circularity); w = 1 if vol252_t < med (low-vol), w = 0 if high-vol (gated) or continuous blend w = clip(1 - (vol/med - 1), 0, 1) for smooth variant.
- All weights use only information available at t; factor value at t uses prices ≤ t-20.

## Experimental log
| # | Variant | Receipt | Decision |
|---|---------|---------|----------|
| E1 | V0 unconditional mom_20_120 | FAILED — HTTP 502 sidecar relay timeout (×3) | service down |
| E2 | V0 minimal, --no-causality | FAILED — HTTP 502 sidecar relay timeout | service down |
| E3 | V0 minimal retry | FAILED — HTTP 502 sidecar relay timeout | service down |

## Infrastructure failure log
All 5 `/evaluate.py` attempts (full and minimal factors, with/without causality check) returned
`HTTP 502: {"error": "sidecar relay error: TimeoutError"}` or client-side 90s timeouts. The trusted
evaluation backend never returned a receipt (harness: evals=0). `/tools/backtest.py` not run for
the same reason. Minimal-factor attempts rule out factor compute cost as the cause.

## Final decision rationale
- Shipped `factor.py` = V2 continuous causal blend (design choice: graceful degradation, no hard
  sample split, warm-up neutrality). V1 binary gate kept in git-style history of this file only.
- `claims.json` = `insufficient`, mean/t10 = 0.0 placeholders: contract forbids `supports`/`opposes`
  without a signed receipt, and fabricating metrics would violate the honesty contract.
- No direction flip, no post-hoc rationalization: hypothesis stands untested.
