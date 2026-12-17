# Research Report: Downside Semi-Volatility Incremental Study (sel_downside_beta_16y, Tier 2)

## Hypothesis
Lower trailing 60-day downside semi-volatility — std of negative daily returns over trailing 60 days, negated so lower downside risk predicts HIGHER 5-day returns (direction +1) — provides predictive value for 5-day forward returns on 2010–2025 CSI500, and specifically **incremental** value beyond `vol10`, `low_turn60`, `log_float_mv`, and PIT `industry_id`.

## Final factor (`factor.py`)
Raw implementation: `factor = -std(r_t | r_t < 0, trailing 60d, min 10 negative obs)`, masked to `in_csi500 == 1 & tradable == 1`. Strictly causal (trailing window only; causality check passed, max_abs_diff 0.0).

## Receipt metrics (signed, exp-001-43f61fb5; re-verified on final file)
| Metric | Value |
|---|---|
| Mean RankIC | **0.02568** |
| Newey-West t(10) | **4.3088** |
| p (two-sided) | 2e-05 |
| Days / coverage | 3880 / 99.61% |
| Q5−Q1 5d ret | 3e-05 |
| Biweekly rank autocorr | 0.8899 |
| Implied biweekly TopK turnover | 6.96x/yr |

Sub-period stability (strengthening, no post-2021 decay — unlike the KB-falsified liquidity-instability factor):
- 2010–2016: IC 0.0111 (t=1.45, n=1700)
- 2017–2021: IC 0.0306 (t=2.94, n=1217)
- 2022–2025: IC 0.0452 (t=3.12, n=963)
- Annual: positive in 14/16 years; only 2010 (−0.0125), 2015 (−0.0130), 2025 (−0.0140) negative.

Causal vol regimes: low-vol IC 0.0400 vs high-vol IC 0.0084 — signal concentrated in calm markets.

## Incremental / control results (core of the study)
Baseline rank correlations: `vol10` −0.508, `low_turn60` +0.527, `rolling_beta60` −0.550, `log_float_mv` −0.025, `ret5` +0.064, `mom_230_20` −0.162.

| Specification | Residual IC | NW t(10) |
|---|---|---|
| Residualized on size + industry + beta | 0.02147 | 7.32 |
| **Full controls (+ low_turn60 + vol10 + ret5)** | **0.00126** | **0.465** |

**Verdict on incrementality: falsified.** The raw signal is significant in isolation but carries essentially zero incremental value beyond `vol10` + `low_turn60` (+ size/industry/ret5). It is a repackaged low-volatility/low-turnover effect.

### Raw vs neutralized implementations
- v2 industry+size double-demeaned (exp-002): RankIC 0.01999 (t=5.38); full-control residual IC 0.00125 (t=0.485); turnover 7.87x. Neutralization slightly lowers raw IC, leaves the incremental conclusion unchanged.
- v3 downside/total-vol asymmetry ratio `-(dsemivol60/vol60)` (exp-003): RankIC **−0.02861** (t=−7.88); full-control residual IC **−0.01407 (t=−6.35)**; negative in 15/16 years. The component of downside risk NOT explained by total vol predicts the **opposite** sign: conditional on total vol and turnover, stocks with downside-concentrated dispersion earn HIGHER 5-day returns. The raw positive IC is entirely borrowed from the total-vol/turnover component.

## Strategy & turnover attribution (bt-001-00d21c97, TS-CSNet V2 biweekly Top-50, 2017–2025)
| Fee stress | Ann_Excess | IR |
|---|---|---|
| 0x | +0.86% | — |
| 1x | **−0.95%** | −0.166 |
| 2x | **−2.72%** | −0.323 |

Ann_OneWay_Turnover 6.30x, ExPost_Beta 0.64, Sharpe 0.142, Avg_Holdings 51.6. Attribution: gross excess (+0.86%/yr) is thin because the factor adds nothing beyond already-captured low-vol/low-turnover exposure; 6.3x annual turnover makes fees decisive — even 1x fees flip net excess negative, and 2x fees make it clearly unviable. Yearly excess is highly uneven: best 2022 +11.2%, 2023 +12.0%, 2018 +7.9%; worst 2025 −20.7% (consistent with 2025 annual IC −0.014), 2020 −11.6%, 2019 −5.9%.

## Conclusion
- H1 (raw directional): **supported** — IC 0.02568, t=4.31, p=2e-05, stable-to-strengthening across sub-periods.
- H2 (incremental beyond vol10/low_turn60/log_float_mv/industry_id): **falsified** — residual IC 0.00126 (t=0.465); the pure asymmetry component is significantly opposite-signed (−0.0141, t=−6.35).
- H5 (strategy): gross-only viability; net-of-fee excess negative at 1x and 2x.
- `claims.json` verdict = `supports` per the contract (days ≥ 100, direction×mean = +0.0257 ≥ 0.01, p ≤ 0.05), with the incremental falsification documented here and in `notes.md`.

## Limitations
- The assigned direction is confirmed only for the raw signal; the incremental claim — the actual research question — is negative. Do not deploy this as an alpha overlay on top of a vol/turnover-controlled model.
- The opposite-sign asymmetry residual (v3) is a post-hoc observation from 3 trials; it was not pre-registered with that sign and would need independent confirmation before use (flipping it was prohibited by the no-direction-flip rule).
- Backtest covers the exposed 2017–2025 panel only, no market-impact/delisting-recovery modeling; 2025 decay suggests regime sensitivity.
- PIT fundamentals unavailable before 2014, so no fundamental-control variants were tested.
