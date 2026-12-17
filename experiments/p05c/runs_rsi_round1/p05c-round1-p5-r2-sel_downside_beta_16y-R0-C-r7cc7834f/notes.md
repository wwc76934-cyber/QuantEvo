# Research Notes — sel_downside_beta_16y (Tier 2: Downside Semi-Volatility Incremental Study)

## Pre-registered hypotheses (before any /evaluate.py run)
- **H1 (primary)**: Lower trailing 60-day downside semi-volatility (std of negative daily returns over trailing 60d, negated so factor = -semivol) predicts HIGHER 5-day forward returns in 2010–2025 CSI500. Assigned direction: **+1**.
- **H2 (incremental)**: The signal retains positive RankIC after cross-sectional neutralization vs PIT `industry_id` + `log_float_mv` (industry/size-neutralized variant), i.e., it is not just a size/industry proxy.
- **H3 (incremental beyond vol10)**: Downside semivol adds value beyond total-vol proxy `vol10`, `low_turn60`, `log_float_mv`, `industry_id` — measured via the receipt's cross-sectional OLS residual IC (baselines incl. vol10, low_turn60, log_float_mv, industry_id) and, if needed, an explicit vol10-residualized variant.
- **H4 (stability)**: Effect is stable across sub-periods (2010–2016 / 2017–2021 / 2022–2025) and volatility regimes; no late-sample decay like fk-p05a liquidity instability (which decayed to t=-0.69 post-2021).
- **H5 (costs)**: If IC holds, TS-CSNet V2 biweekly Top-50 backtest shows acceptable turnover and non-negative Ann_Excess at 1x–2x fees.

Decision rule: verdict `supports` requires days>=100, direction*mean >= 0.01, p<=0.05 (or strong incremental evidence); `opposes` if significant opposite sign; else `insufficient`. Direction will NOT be flipped post-hoc.

## Experimental log
### Iteration 1 — raw downside semivol (negated) — exp-001-6c83d448
- Definition: r_t = hfq_close.pct_change(); neg returns only; rolling 60d std (min_periods 20); factor = -std; masked to in_csi500==1 & tradable==1.
- Result (signed receipt): days=3880, coverage 0.981, **mean RankIC 0.02545, NW t=4.27, p=2e-05**. Sub-periods: 2010-16 IC 0.0112 (t=1.46, weak), 2017-21 IC 0.0299 (t=2.88), 2022-25 IC 0.0451 (t=3.10) — strengthens over time, no fk-p05a-style decay, but 2025 annual IC -0.014. Regimes: low-vol IC 0.0399 vs high-vol IC 0.0080. Baseline corrs: vol10 -0.508, low_turn60 +0.527, rolling_beta60 -0.566, log_float_mv -0.025. Incremental OLS: resid size+ind+beta IC 0.02096 (t=7.26); **resid full ctrl (lowturn+vol+ret5+size+ind) IC 0.00135 (t=0.50) → no incremental value beyond vol10+low_turn60**.

### Iteration 2 — industry/size-neutralized variant — exp-002-8292eac4
- Implementation: per-date cross-sectional OLS residual of raw -semivol on industry dummies + log(float_mv), valid cells only (causal: same-date known characteristics).
- Result (signed receipt): days=3880, **mean RankIC 0.02008, NW t=5.23, p≈0** — lower IC than raw but HIGHER t (cleaner signal). Sub-periods: 0.0100 (t=1.67) / 0.0232 (t=3.55) / 0.0338 (t=4.59); 2025 annual IC -0.0009. Regimes: low-vol 0.0323 vs high-vol 0.0054. Corrs drop as expected (vol10 -0.395, low_turn60 0.408, beta -0.410, size ~0). Full-ctrl resid IC 0.00100 (t=0.38) → still not incremental beyond vol10+low_turn60. Implied biweekly topK turnover 7.59x.
- **Decision**: keep neutralized variant as final factor.py — higher NW t (5.23 vs 4.27), removes size/industry confounds, more stable late-period t-stats; direction unchanged (+1).

### Iteration 3 — TS-CSNet V2 backtest (neutralized, direction +1) — bt-001-8292eac4
- Engine: biweekly Top-50, CSI500 2017-2025. **Ann_OneWay_Turnover 6.86x; Ann_Excess: 0x -0.12%, 1x -2.08% (IR -0.364), 2x -3.99% (IR -0.617)**; ExPost_Beta 0.774; Avg_Holdings 52.4.
- Yearly excess: positive 2021 (+8.5%), 2022 (+5.5%), 2023 (+8.3%); negative 2017-2020, worst 2025 (-13.6%, matching 2025 annual IC ≈ 0).
- Interpretation: gross excess ≈ 0 → the factor's standalone IC does not translate into net alpha; consistent with the null full-control residual IC (signal largely redundant with low_turn60 + vol10).

## Final verdict rationale
- H1 standalone direction: **supported** (final receipt: mean 0.02008, t=5.23, p≈0, days=3880; direction*mean=0.020 >= 0.01, p<=0.05).
- H2 industry/size-neutralized: supported (resid size+ind+beta IC 0.020, t=7.35).
- H3 incremental beyond vol10+low_turn60+ret5+size+ind: **NOT supported** (resid IC 0.001, t=0.38-0.50 across both variants) → the downside-semivol premium is largely a repackaging of the low-turnover + low-total-vol premium.
- H4 stability: mixed — significant and strengthening 2017-2024, insignificant 2010-2016, flat/negative 2025.
- H5 net-of-fee viability: **fails** (6.86x turnover; -2.08% @1x, -3.99% @2x; gross ≈ 0).
- claims.json verdict = "supports" per the objective receipt contract for the final factor (standalone claim), with the incremental and net-of-fee limitations stated explicitly in report.md.
