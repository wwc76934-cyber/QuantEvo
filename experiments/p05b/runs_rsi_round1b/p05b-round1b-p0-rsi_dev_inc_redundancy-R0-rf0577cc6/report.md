# Research Report: Intraday Range Amplitude — Incremental Value Beyond vol10 / low_turn60 / Size / Industry

**Task:** rsi_dev_inc_redundancy (Tier 2) · **Assigned direction:** +1 (lower amplitude ⇒ higher 5d return)
**Panel:** real_16y CSI500, 2009-01-05 → 2025-12-31 (4,130 days, 1,681 stocks; evaluated days 3,880)
**Final factor (V3):** `-(mean_10d((hfq_high - hfq_low) / hfq_close))`, residualized per-date cross-sectionally against `vol10`, `low_turn60`, `log(float_mv)`, and PIT `industry_id` dummies.

---

## 1. Hypotheses (pre-registered in notes.md before evaluation)
- **H1:** Negated amplitude has positive 5-day RankIC standalone.
- **H2:** Most of it is redundant with `vol10`/`low_turn60`/size/industry; genuine increment = what survives residualization.
- **H3:** Smoothing reduces turnover without destroying IC.
- **H4:** Any residual effect decays in 2022–2025.

## 2. Evidence ladder (all metrics from signed /evaluate.py receipts)

| Variant | RankIC | NW t(10) | p | Turnover (biweekly, ann.) | Corr vol10 | Full-ctrl residual IC |
|---|---|---|---|---|---|---|
| V1 raw `-(h-l)/c` (exp-001) | 0.04087 | 9.261 | ≈0 | 18.15x | **-0.564** | 0.00901 (t=6.17) |
| V2 10d-smoothed (exp-002) | 0.04908 | 8.348 | ≈0 | 12.73x | **-0.821** | 0.02040 (t=8.61) |
| **V3 smoothed + residualized (exp-003, FINAL)** | **0.01818** | **7.679** | **≈0** | 20.26x | -0.058 | 0.01473 (t=6.52)* |
| V4 20d-smoothed + residualized (exp-004) | 0.01582 | 6.069 | ≈0 | 18.27x | -0.066 | 0.01430 (t=5.84) |

\* Host-side stricter residual additionally controls `ret5` and `rolling_beta60` on top of V3's own neutralization.

**Key readings**
- Raw amplitude is a *strong but largely redundant* signal: corr -0.56 with `vol10`, +0.32 with `low_turn60`; only ~22% of its IC (0.009/0.041) survives full controls in daily form.
- 10-day smoothing **raises** the full-control residual IC from 0.0090 → 0.0204: the transitory daily noise is what overlaps with `vol10`/`ret5`; the persistent amplitude level carries the unique information (H3 confirmed).
- The final controlled form keeps **all baseline correlations ≈ 0** (max |ρ| = 0.069) — a genuinely orthogonal signal.

## 3. Sub-period stability (V3 final)
| Period | Mean IC | NW t(10) |
|---|---|---|
| 2010–2016 | 0.02236 | 6.01 |
| 2017–2021 | 0.01021 | 2.70 |
| 2022–2025 | 0.02089 | 4.29 |

Positive and significant in **all three** sub-periods; weakest in 2017–2021, strongest in 2022–2025 (annual IC negative only in 2019, -0.0013). **H4 refuted — no late-period decay**, unlike the KB's liquidity-instability falsification. Volatility-regime split is benign (high-vol 0.0234 / low-vol 0.0139).

## 4. Strategy & turnover attribution (/tools/backtest.py, TS-CSNet V2 biweekly Top-50, 2017–2025)
| Variant | Ann_Excess 0x | 1x | 2x | Turnover | ExPost Beta | IR (1x) |
|---|---|---|---|---|---|---|
| V3 controlled (bt-001) | -3.49% | **-8.61%** | -13.43% | 18.91x | 0.963 | -1.56 |
| V2 smoothed raw (bt-002) | -1.59% | **-4.67%** | -7.66% | 11.09x | 0.656 | -0.50 |

**Neither form monetizes as a standalone Top-50 strategy — negative even at 0x fees.** Attribution: (i) residualization re-injects ranking noise (daily autocorr 0.98 → 0.92; turnover 12.7x → 20.3x), (ii) the incremental IC (~0.015–0.018) is an order of magnitude below what a concentrated 50-name biweekly book needs after ~11–19x annual turnover, (iii) yearly table shows catastrophic excess in 2017 (-13.4%), 2020 (-14.5%), 2025 (-12.9%) for V3 — the signal's calm-stock tilt gets run over in momentum regimes. V2's defensive beta (0.66) cushions but does not rescue it.

## 5. Verdict
**supports** — the final controlled factor's own receipt: mean RankIC **0.01818**, NW t **7.679**, p ≈ 0, days 3,880 (≥100; direction×mean ≥ 0.01; p ≤ 0.05). Incremental value is **genuine but modest**: ~45% of the raw IC survives full neutralization (0.0182/0.0409), and it remains significant under the host's stricter control set (0.01473, t=6.52).

## 6. Honest limitations
1. **Not monetizable standalone** — negative net excess at all fee levels; the increment is a cross-sectional IC phenomenon, not a strategy. Appropriate role: small auxiliary sleeve in a multi-factor composite alongside low_turn60-type signals, where its orthogonality (|ρ|≤0.07) adds diversification.
2. **Residual form's turnover (20.3x implied / 18.9x realized)** is a real cost barrier; longer smoothing (V4) trades IC for turnover without solving the economics.
3. Historical, exposed 2017–2025 backtest panel; no market-impact modeling, lockup/delisting recovery caveats per engine notes; not an out-of-sample blind test.
4. `low_turn60` reconstructed in-factor as `-mean(turn,60)` approximates the host baseline; the host-side residual IC (which uses the canonical controls) confirms conclusions are not sensitive to this choice.
5. Mid-period (2017–2021) increment is the weakest link (t=2.7); a regime-conditional deployment would be required but was not tested here.

## 7. Deliverable consistency
- `factor.py` = V3 (exp-003 receipt: mean 0.01818, t10 7.6786) — mirrored exactly in `claims.json`.
- Trials: 4 valid archived `/evaluate.py` runs (exp-001…exp-004); 2 backtest receipts (bt-001, bt-002).
- All factor code strictly causal: trailing windows only, per-date cross-sectional residualization, universe-masked; evaluator causality check passed on every run (max_abs_diff 0.0).
