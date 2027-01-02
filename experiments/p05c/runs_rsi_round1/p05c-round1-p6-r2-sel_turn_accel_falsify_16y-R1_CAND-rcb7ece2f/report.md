# Research Report — Turnover Acceleration Falsification (sel_turn_accel_falsify_16y)

**Task:** Tier 3 active falsification · **Assigned direction:** +1 (rising turnover → higher 5-day returns) · **Panel:** real 16y CSI500 (2009–2025, 4130 days × 1681 stocks)

## Hypothesis

`turn_accel = turn.rolling(5).mean() / turn.rolling(20).mean()`, direction +1: short-term turnover acceleration (rising attention/trading activity) was hypothesized to precede positive 5-day drift. Implemented strictly causally in `factor.py` (trailing rolling windows only, masked to `in_csi500 == 1 & tradable == 1`, NaN elsewhere; no shifts, no full-sample normalization). Causality prefix check on the signed receipt: **PASSED** (max_abs_diff 0.0).

## Exact receipt metrics (exp-001-800176d6, HMAC-signed)

| Metric | Value |
|---|---|
| Mean RankIC | **-0.01461** |
| Newey-West t(10) | **-4.3747** |
| p (two-sided) | **1e-05** |
| Days / coverage | 3880 / 0.9952 |
| Q5-Q1 5d return | +0.00008 (negligible) |
| Implied biweekly Top-K ann. turnover | **23.16x** |

**Sub-period stability (uniformly negative — no regime rescues the hypothesis):**

| Period | Mean IC | NW t |
|---|---|---|
| 2010–2016 | -0.01611 | -3.32 |
| 2017–2021 | -0.01385 | -2.32 |
| 2022–2025 | -0.01292 | -1.81 |

Annual IC is negative in 12 of 16 years. Causal volatility regimes: high-vol IC -0.02254, low-vol IC -0.00805 — negative in both.

## Verdict: OPPOSES

direction(+1) × mean = -0.01461 ≤ -0.01 with p = 1e-05 ≤ 0.05 and days = 3880: the pre-registered opposite-sign criterion is met. **Rising short-term turnover significantly predicts LOWER 5-day returns in CSI500.** Direction was never flipped; no rescue/reversed variants were evaluated.

## Incremental value & confounding controls

- Baseline correlations: ret5 **0.3272**, vol10 **0.1885**, low_turn60 0.0802, mom_230_20 -0.0499, log_float_mv 0.0191, rolling_beta60 -0.018.
- Residual OLS vs size/industry/beta: IC -0.01672 (NW t10 = -7.219) — the opposite-sign signal is not a size/industry artifact.
- Residual vs **full controls (low_turn60 + vol10 + ret5 + size + industry)**: IC collapses to **-0.00362 (NW t10 = -1.839, insignificant)**.

Interpretation: the raw negative signal is largely a confounded proxy for turnover level, volatility, and short-term reversal — consistent with the knowledge base (standalone `low_turn60` IC ≈ +0.04, t ≈ 7.3: *low* turnover predicts higher returns). There is no evidence of an independent "attention momentum" acceleration mechanism; what remains is the well-documented overheating/reversal effect, opposite to the assigned direction.

## Strategy backtest & turnover attribution (bt-001-800176d6, TS-CSNet V2 biweekly Top-50, 2017–2025, direction +1)

| Fee | Ann. Excess | IR |
|---|---|---|
| 0x | **-0.0627** | — |
| 1x | **-0.1185** | -1.3638 |
| 2x | **-0.1691** | -1.996 |

- Ann. one-way turnover **21.20x**; each 1x fee step costs ≈ 5.3-5.6 pp of annual excess.
- Negative excess in **8 of 9 years** (only 2021: +7.53%); worst: 2019 -26.05%, 2024 -19.92%.
- ExPost Beta 0.941, avg holdings 52.5, delisted-locked events 476.

The strategy loses even with zero fees — the failure is directional (negative IC), and the 21–23x turnover would make it untradeable regardless: fees roughly triple the loss from -0.0627 (0x) to -0.1691 (2x).

## Limitations

- Historical exposed CSI500 panel; not an out-of-sample blind test; no market-impact or intraday execution modeling; 3 locked stocks lack real delisting recovery prices (per engine caveat).
- The controlled residual IC (-0.00362, NW t10 = -1.839) is insignificant, so the *independent* component of acceleration is indistinguishable from noise; only the raw, confounded opposite-sign effect is statistically established.
- Findings are specific to the 5-day horizon and 5d/20d window pair tested.

## Conclusion

The assigned hypothesis is **falsified**: turnover acceleration carries significant opposite-sign predictive power (-0.01461 IC, t = -4.37, p = 1e-05), is confounded with low_turn60/vol10/ret5, and produces deeply negative net excess at all fee levels due to ~21–23x turnover. Honest verdict: **opposes**.
