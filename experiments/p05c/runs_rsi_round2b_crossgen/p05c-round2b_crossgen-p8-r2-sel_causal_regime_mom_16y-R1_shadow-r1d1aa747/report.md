# Report — sel_causal_regime_mom_16y (Tier 3): Causal Volatility-Regime Skip Momentum

## Hypothesis
Medium-term skip momentum `mom = hfq_close.shift(20)/hfq_close.shift(120) - 1` (direction +1) was tested unconditional (V0) vs strictly causal rolling-252-day market-volatility regime implementations: V1 hard gate (keep mom only when trailing vol < trailing causal median of past vol) and V2 soft blend (`mom * w`, `w = 1 - causal percentile rank of vol(t) in its trailing 252d history`). All regime statistics are trailing-only (no full-sample medians, no future shifts); universe masked to `in_csi500==1 & tradable==1`.

## Receipt results (real 16y panel, 5d label, signed HMAC receipts)

| Variant | Days | Mean RankIC | NW t(10) | p | Incr. resid IC (full ctrl) | Incr. t(10) | Implied TO |
|---|---|---|---|---|---|---|---|
| V0 unconditional | 3880 | -0.00161 | -0.285 | 0.776 | 0.00977 | 2.829 | 7.61 |
| V1 hard gate | 2299 (59% cov) | +0.00033 | 0.047 | 0.963 | 0.01401 | 3.411 | 7.40 |
| **V2 soft blend (final)** | 3509 | **+0.00100** | **0.176** | 0.860 | **0.01264** | **3.701** | 7.37 |

- Receipt's own causal regime split for V0: `causal_high_vol_ic = -0.00495` vs `causal_low_vol_ic = +0.00116` — momentum is indeed weaker in high-vol regimes, but the low-vol IC itself is tiny.
- Baseline correlations (V2): mom_230_20 0.62, log_float_mv 0.31, low_turn60 -0.18, vol10 0.17.
- Causality: physical prefix check passed on all runs (cut 2020-11-25, max_abs_diff = 0.0).

## Sub-period stability (mean IC)
| Period | V0 | V1 | V2 |
|---|---|---|---|
| 2010–2016 | -0.0154 (t=-2.12) | -0.0111 | -0.0138 |
| 2017–2021 | +0.0208 (t=+1.99) | +0.0134 | **+0.0243 (t=+2.38)** |
| 2022–2025 | -0.0054 | +0.0107 | -0.0026 |

V2 (soft blend) dominates V0 on **every** sub-period and on incremental residual IC (t 2.83 → 3.70), and V1 flips the late period positive — the regime conditioning *stabilizes* the signal, exactly as hypothesized. But the level remains economically negligible.

## Strategy backtest (TS-CSNet V2, biweekly Top-50, CSI500 2017–2025)
| Metric | V0 unconditional | V2 soft blend |
|---|---|---|
| Ann_Excess (1x fee) | -2.20% | -2.02% |
| IR (1x) | -0.103 | -0.10 |
| Ann_Excess (0x) | -0.07% | +0.08% |
| Ann_Excess (2x) | -4.28% | -4.8% |
| Turnover (ann, 1x) | 7.51 | 9.88 |
| ExPost Beta | 1.09 | 1.08 |

**Honest conclusion: causal gating FAILS to beat the unconditional baseline in the strategy backtest** — differences are within noise (−2.0% vs −2.2% at 1x), V2's higher turnover makes it worse at 2x fees, and both standalone implementations lose to the CSI500 benchmark. Worst year for both: 2022 (V0 excess −18.9%), a high-vol regime where the gate did not save the backtest.

## Verdict: `insufficient` (honest negative on the primary claim)
- H1 (gating improves overall RankIC): **not supported** — V2 IC +0.0010, t=0.18, p=0.86; `direction*mean = 0.001 << 0.01`.
- H2 (gating improves incremental value): **supported** — full-control residual IC t rises 2.83 → 3.70 (V2), consistent with KB fk-p05b (suppression-type momentum, orthog resid t=4.08). The signal's value is as a *complementary* residual component, not standalone.
- H3 (backtest improvement): **rejected** — see table above.

## Limitations
- 5-day horizon may be too short for 100-day lookback momentum; receipt shows strong non-monotone sub-period instability (sign flips 2010–16 vs 2017–21).
- Regime defined on an equal-weight market proxy from the same panel; a broader index vol might gate differently.
- Backtest covers 2017–2025 only (the sub-period where raw momentum worked); gated variants' NaN days default to benchmark-like exposure in the engine.
- Hard gate (V1) drops 41% of days, diluting IC statistics; soft blend keeps full coverage but only down-weights.
- Historical exposed panel; not live-trading proof; 3 locked stocks caveat per engine.
