# Research Report — Downside Semi-Volatility (60d) Incremental Study, 2010–2025 CSI500

**Task**: sel_downside_beta_16y (Tier 2) · Assigned direction: **+1** (lower downside risk → higher 5-day return) · Final factor: industry/size-neutralized −(60d downside semi-vol)

## Hypothesis
Lower trailing 60-day downside semi-volatility — std of negative daily returns over trailing 60 trading days, negated — predicts higher 5-day forward open-to-open returns, and provides incremental value beyond `vol10`, `low_turn60`, `log_float_mv`, and PIT `industry_id`.

## Final signed receipt (exp-002-8292eac4, factor_code 8292eac4, HMAC 41f53987…)
| Metric | Value |
|---|---|
| Days / coverage | 3880 / 0.981 |
| Mean RankIC | **0.02008** |
| Newey-West t(10) | **5.226** (p ≈ 0) |
| Sub-period IC (t) | 2010–16: 0.0100 (1.67) · 2017–21: 0.0232 (3.55) · 2022–25: 0.0338 (4.59) |
| Annual IC | positive 2011–2024 except 2015 (−0.021); 2025 ≈ 0 (−0.0009) |
| Causal regimes | low-vol IC 0.0323 vs high-vol IC 0.0054 |
| Baseline corrs | vol10 −0.395 · low_turn60 +0.408 · rolling_beta60 −0.410 · log_float_mv −0.001 · ret5 0.055 |
| Causality prefix check | passed (max_abs_diff 0.0, cut 2020-11-25) |

Raw variant (exp-001-6c83d448): RankIC 0.02545, t=4.27, p=2e-05 — same story, slightly higher IC but lower t.

## Incremental / control results
- **vs industry + size + beta**: residual IC **0.0201, t=7.35** (raw: 0.0210, t=7.26) → the effect is *not* a size/industry/beta artifact.
- **vs full controls (`low_turn60` + `vol10` + `ret5` + size + industry)**: residual IC **0.0010, t=0.38** (raw: 0.00135, t=0.50) → **no incremental predictive value beyond the low-turnover and total-volatility pair**. The downside-semivol premium is largely a repackaging of the low-turnover + low-vol premium (corr with `low_turn60` +0.41–0.53, with `vol10` −0.40–0.51).

## Strategy & turnover attribution (bt-001-8292eac4, TS-CSNet V2 biweekly Top-50, 2017–2025)
- Ann one-way turnover **6.86x**; Ann_Excess: **0x −0.12%, 1x −2.08% (IR −0.364), 2x −3.99% (IR −0.617)**; ExPost_Beta 0.774; avg holdings 52.4.
- Gross excess ≈ 0 → the standalone IC does not survive as net alpha; fees convert a flat gross result into −2% to −4% annually. Yearly excess positive only in 2021 (+8.5%), 2022 (+5.5%), 2023 (+8.3%); worst 2025 (−13.6%), matching the ≈0 2025 annual IC.

## Sub-period stability
Strengthens over time (t: 1.67 → 3.55 → 4.59) — the opposite of the fk-p05a liquidity-instability decay pattern — but the early period (2010–2016) is insignificant alone and 2025 is flat, so the signal is regime-dependent (much stronger in low-vol regimes: 0.032 vs 0.005).

## Verdict
`supports` for the standalone/neutralized direction claim (direction×mean = 0.020 ≥ 0.01, p ≤ 0.05, days = 3880). **However, the core incremental hypothesis is rejected**: after controlling for `vol10` + `low_turn60` (+ ret5, size, industry), residual IC ≈ 0.001 (t ≈ 0.4), and the factor fails net of fees as a standalone Top-50 strategy.

## Limitations
- Historical CSI500 panel only; not an out-of-sample blind test; no market-impact or intraday execution modeling (backtest lockup caveat).
- Full-control residual IC is a linear (OLS) increment test; non-linear/conditional value (e.g., semivol only within high-turnover stocks) untested here.
- 2010–2016 insignificance and 2025 weakness suggest the effect may be regime-contingent rather than a stable premium.
- Fundamentals fields unused; neutralization limited to industry dummies + log float_mv.
