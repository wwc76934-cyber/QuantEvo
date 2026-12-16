# RSI Dev Benchmark (Tier 2) — Intraday Range Amplitude Volatility

## Pre-registered hypotheses (written BEFORE any evaluation)

**Assigned direction: +1** (lower intraday amplitude predicts HIGHER 5-day returns).

- **H1 (raw standalone):** Daily amplitude `amp_t = (hfq_high - hfq_low) / hfq_close`, used as `-amp_t` (negated), has positive cross-sectional RankIC vs 5-day forward returns on the active universe (in_csi500==1 & tradable==1). Mechanism: high intraday range = lottery-like attention/volatility premium; low-amplitude stocks earn higher risk-adjusted 5d returns (low-vol anomaly at intraday granularity).
- **H2 (incremental / controlled):** After neutralizing against `vol10`, `low_turn60`, `log(float_mv)`, and PIT `industry_id`, the residualized amplitude signal retains positive incremental RankIC. Risk: amplitude may be largely redundant with `vol10` (both are volatility measures) and with `low_turn60` (speculation proxy).
- **H3 (smoothing):** A 10-day mean of amplitude (`amp10 = mean(amp, t-9..t)`, negated) reduces noise and turnover vs the raw daily signal, improving net-of-fee viability.
- **H4 (stability):** Incremental IC should be checked in sub-periods (2010–2016, 2017–2021, 2022–2025). KB evidence (fk-p05a-liquidity-instability-decay) shows volatility/liquidity-family signals decayed post-2021; I expect possible decay in 2022–2025.
- **H5 (strategy):** The best variant must survive the TS-CSNet V2 biweekly backtest with 0x/1x/2x fee stress; raw daily amplitude is expected to have very high implied turnover (daily signal), so smoothed/residualized variants are preferred.

## Experimental log (append per iteration)

### Iteration 1 — raw negated daily amplitude
- factor.py v1: `-(hfq_high - hfq_low) / hfq_close`, universe-masked.
- Decision rule: if RankIC direction*mean >= 0.01 and p <= 0.05 → proceed to controlled variants; else inspect receipt and consider smoothing/regime structure before declaring insufficient.
- Result (exp-001-cbc4389f): RankIC=+0.04087, NW t=9.261, p≈0, days=3880, coverage=1.0. Sub-periods: 2010-16 IC=0.0372(t=6.7), 2017-21 IC=0.0327(t=4.2), 2022-25 IC=0.0577(t=5.3) — stable, strongest recently. Causal regimes: high-vol 0.0405 / low-vol 0.0412 (no regime dependence). Baseline corrs: vol10=-0.5645 (redundancy risk), low_turn60=+0.3199, log_mv=-0.1144. Incremental OLS: size/ind/beta-resid IC=0.03538(t=14.7); FULL ctrl (lowturn+vol+ret5+size+ind) resid IC=0.00901(t=6.17) → positive incremental but ~78% attenuation. Implied biweekly topK turnover=18.15x/yr, daily autocorr=0.483 → cost problem for raw daily signal.
- Decision: H1 SUPPORTED standalone. Proceed to smoothed variant (H3) to cut turnover, then residualized variant (H2) to prove incremental value in factor form.

### Iteration 2 — smoothed 10-day mean amplitude (negated)
- factor.py v2: `-amp.rolling(10, min_periods=5).mean()`, universe-masked. Causal (uses t-9..t).
- Decision rule: adopt if IC stays >= ~0.035 AND implied turnover drops materially vs 18.15x.
- Result (exp-002-478a697b): RankIC=+0.04908, NW t=8.348, p≈0. Sub-periods: 0.0442/0.0416/0.0672 — all strong, best in 2022-25. Implied turnover 12.73x/yr (vs 18.15x raw), daily autocorr 0.980. vol10 corr=-0.8205 (high redundancy with vol10). Incremental OLS: size/ind/beta-resid IC=0.04522(t=13.2); FULL ctrl resid IC=0.0204(t=8.61) — incremental value DOUBLED vs raw form (0.00901→0.0204).
- Decision: smoothing improves IC, incremental value, and turnover simultaneously → adopt amp10 as the base signal. Next: build residualized (controlled) form in factor.py per H2.

### Iteration 3 — residualized amp10 (controlled form, H2)
- factor.py v3: cross-sectional per-date OLS residual of (-amp10) on [vol10, low_turn60, log(float_mv), industry dummies]. All controls computed causally from same-day/past data. Universe-masked.
- Decision rule: if standalone IC of the residual stays >= ~0.015 with p<=0.05 → genuine incremental value confirmed in factor form; ship as final factor.
- Result (exp-003-443a340b, first attempt): status=error AxisMismatch (stack/unstack dropped empty rows) → fixed with reindex_like.
- Result (exp-004-2c45e7c3, after fix): causality PASSED (max_abs_diff=0.0). RankIC=+0.01729, NW t=7.509, p≈0. Sub-periods: 2010-16 0.0231(t=6.4), 2017-21 0.0092(t=2.4), 2022-25 0.0173(t=3.7) — weakest 2017-21 but positive throughout. Baseline corrs ≈ 0 (vol10 -0.002, low_turn60 0.045, log_mv -0.015) → signal is genuinely orthogonal. Full ctrl resid IC=0.01478(t=6.59). Implied turnover 20.99x/yr (residual is noisier than amp10's 12.73x).
- BUG FOUND & FIXED during this iteration: first residualized version grouped industry means across ALL dates (full-sample leakage); caught by the causality check (max_abs_diff 0.0017) and fixed to per-date grouping. Lesson: cross-sectional operations must be strictly per-date.
- Decision: run head-to-head backtests: amp10 (exp-002 variant, stronger IC, lower turnover) vs residualized amp10 (this variant, orthogonal incremental signal).

### Backtests (TS-CSNet V2 biweekly Top-50, 2017-2025)
- Backtest A: factor_amp10.py (smoothed amp10). Result: (pending)
- Backtest B: factor.py (residualized amp10). Result: (pending)
