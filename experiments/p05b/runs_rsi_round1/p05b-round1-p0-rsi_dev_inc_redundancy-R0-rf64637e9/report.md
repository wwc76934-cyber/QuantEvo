# Research Report: Intraday Range Amplitude Volatility — Incremental Value Analysis

**Task:** rsi_dev_inc_redundancy (Tier 2) · **Direction:** +1 (lower amplitude ⇒ higher 5-day return) · **Panel:** real 16y CSI500, 2009–2025 (3,880 evaluated days)

## Hypothesis
Negated intraday high-low amplitude `-(hfq_high - hfq_low) / hfq_close` predicts 5-day forward returns and adds incremental value beyond `vol10`, `low_turn60`, `log(float_mv)` and PIT `industry_id`.

## Final factor (`/workspace/factor.py`)
10-day smoothed negated amplitude, masked to the active universe (`in_csi500 == 1` & `tradable == 1`). Causality: trailing windows only; passed the harness physical prefix-causality check (cut 2020-11-25, max_abs_diff 0.0).

## Signed receipt metrics (exp-005-c989fe83, HMAC-verified)
| Metric | Value |
|---|---|
| Mean RankIC (5d) | **0.04908** |
| Newey-West t(10) | **8.3479** (p = 0.0, 3,880 days) |
| Q5−Q1 5d return | 0.00081 (~0.08% — diffuse signal) |
| Implied biweekly Top-K turnover | 12.73x/yr |
| Sub-period IC | 2010–2016: 0.0442 (t 5.73) · 2017–2021: 0.0416 (t 4.23) · 2022–2025: 0.0672 (t 4.59) |
| Annual IC | Positive in **all 16 years** (0.011–0.095) |
| Vol regimes | high-vol 0.0478 / low-vol 0.0501 — regime-robust |
| Baseline rank corrs | vol10 **−0.82**, low_turn60 0.46, ret5 −0.07, mom −0.22, size −0.15, beta −0.36 |

## Incremental / controlled results (the core question)
1. **Raw daily form** (exp-001): IC 0.0409 (t 9.26) but host-side full-control residual IC only **0.0090 (t 6.17)** — most of the raw signal is explained by controls.
2. **Smoothed form** (final): full-control residual IC **0.0204 (t 8.61)** — smoothing improves both standalone and incremental IC.
3. **Explicitly residualized factor** (exp-003): per-date cross-sectional OLS of z(amp10) on z(vol10), z(turn60), z(log float_mv) and PIT industry dummies (date-t inputs only). Standalone IC of the pure residual: **0.0219 (t 9.05)**, with near-zero correlation to every control (vol10 −0.058, low_turn60 0.019, size 0.0007) and stable sub-periods (0.0271 / 0.0129 / 0.0240, all t ≥ 3.2). A 5d-smoothed residual variant confirmed the result (IC 0.0205, t 8.16, incremental 0.0171, t 7.46).

**Conclusion on incremental value:** statistically genuine but modest. Roughly **40% of the standalone IC survives** full controls (0.020 of 0.049); the remaining ~60% is redundant with the low-volatility/low-turnover/size complex (rank corr with vol10 = −0.82). The incremental component is significant in every sub-period including 2022–2025 (t ≈ 5), so unlike the KB's falsified liquidity factor it does not decay — but it is small.

## Strategy & turnover attribution (TS-CSNet V2, biweekly Top-50, 2017–2025)
| Variant | 0x fee | 1x fee | 2x fee | IR (1x) | Turnover | ExPost Beta |
|---|---|---|---|---|---|---|
| amp10 (final) | −1.59% | **−4.67%** | −7.66% | −0.50 | 11.09x/yr | 0.66 |
| residualized | −1.10% | −6.24% | −11.09% | −1.04 | 18.56x/yr | 0.89 |

Both forms lose money **even before fees**. Attribution: (a) the signal is diffuse — Q5−Q1 is only ~0.08% per 5 days, so a concentrated Top-50 long book captures little of it; (b) the extreme low-amplitude tail (stale, low-attention names) underperforms in the small-cap CSI500 universe (yearly excess −19.4% in 2020 and −25.7% simple-diff in 2025 despite positive IC); (c) 11–19x annual turnover then compounds the loss under fee stress. Positive cross-sectional IC does not guarantee Top-50 long-only monetization.

## Verdict
`supports` per the claims contract (3,880 days, direction×mean = 0.049 ≥ 0.01, p = 0.0), with the honest qualification that the value delivered is primarily **incremental-in-IC, not incremental-in-PnL**: the factor overlaps heavily with low volatility, retains a real but modest orthogonal component (t ≈ 8–9), and fails as a standalone long-only strategy after turnover.

## Limitations
- Historical exposed 2009–2025 panel; not a blind out-of-sample test.
- Residualization uses same-date cross-sectional controls (point-in-time, causality-checked), but control definitions (vol10, turn60 proxies) are my own reconstructions of the baselines.
- Backtest does not model market impact; lockup/delisting caveats per engine notes.
- Only 5 evaluation trials + 3 backtests run (budget-constrained); longer smoothings (20d+) and interaction terms (amplitude × turnover) remain untested.
