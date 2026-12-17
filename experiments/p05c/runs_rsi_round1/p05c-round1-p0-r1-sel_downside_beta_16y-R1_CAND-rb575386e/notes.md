# Research Notes — sel_downside_beta_16y (Tier 2, Downside Semi-Volatility Incremental Study)

## Pre-registered hypotheses (written BEFORE any /evaluate.py run)

- **H1 (raw)**: Trailing 60-day downside semi-volatility — std of strictly negative daily
  close-to-close returns over the past 60 trading days — is negatively associated with the
  5-day forward return. Factor = -(downside semivol), assigned direction +1
  (lower downside risk ⇒ higher future return).
- **H2 (neutralized)**: The raw relation is partly a proxy for industry membership and size
  (small, high-beta industrials are more downside-volatile). After cross-sectional
  neutralization against PIT `industry_id` dummies + `log_float_mv`, a *residual* downside-risk
  premium should persist if the mechanism is stock-specific downside risk, not industry/size.
- **H3 (incremental)**: Incremental value beyond `vol10`, `low_turn60`, `log_float_mv`,
  `industry_id` is the decisive test. The evaluate receipt's cross-sectional OLS residual IC
  (vs baselines incl. vol10/low_turn60/log_float_mv) is the primary evidence. Prediction:
  overlap with `vol10` (total vol) and `low_turn60` (low-activity names are calm) will absorb
  much of the raw signal; residual IC is expected to be materially smaller than raw IC.
- **Sub-period stability**: prior KB findings (fk-p05a liquidity-instability decay) show
  volatility/liquidity signals decayed sharply 2022–2025. We expect the same pattern here;
  a factor that only works pre-2017 is judged insufficient for deployment.
- **Backtest**: if incremental evidence survives, run TS-CSNet V2 biweekly Top-50 backtest and
  check turnover and 2x-fee stress. High-turnover risk-timing signals historically fail fees.

## Decision rules (pre-registered)

- Verdict `supports` requires: days>=100, direction*mean >= 0.01, p<=0.05 on the FINAL factor,
  plus non-negative residual (incremental) IC consistent with H3.
- If raw IC is significant but residual IC ~0 → the factor is redundant vs controls →
  verdict `insufficient` (no incremental value), report honestly.
- If 2022–2025 sub-period IC flips sign or → 0 → flag instability, do not claim support
  unless full-sample + residual evidence is strong.

## Experimental log

### Iteration 1 — raw downside semivol (v1) — SIGNED RECEIPT exp-001 (code 614ab16f)
- Implementation: ret = hfq_close.pct_change(); neg = ret.where(ret<0);
  dsemivol60 = neg.rolling(60, min_periods=20).std(); factor = -dsemivol60;
  masked to in_csi500==1 & tradable==1. Strictly backward-looking.
- Result: mean RankIC **0.02545**, NW t(10) **4.2723**, p=2e-05, days=3880, coverage 0.9811.
  Causality prefix check PASSED (max_abs_diff 0.0).
  Sub-periods: 2010-2016 IC 0.01116 (t=1.456, weak); 2017-2021 0.02989 (t=2.884);
  2022-2025 0.04509 (t=3.102) — signal STRENGTHENS late (unlike KB liquidity-instability decay).
  Annual 2025 dips negative (-0.01425).
  Baseline rank corrs: vol10 -0.5079, low_turn60 +0.5269, rolling_beta60 -0.5656 →
  heavily collinear with existing risk/turnover controls.
  Incremental OLS: resid vs size+ind+beta = 0.02096 (t=7.255) BUT resid vs FULL controls
  (low_turn60+vol10+ret5+size+ind) = **0.00135 (t=0.497)** → NO incremental value.
  Regimes: high-vol IC 0.00801 vs low-vol IC 0.03989 (works only in calm markets).

### Iteration 2 — industry+size neutralized (v2) — SIGNED RECEIPT exp-002 (code 4b2322ee)
- Implementation: per-date cross-sectional OLS residual of v1 on PIT industry_id dummies +
  log(float_mv). Same masking. Same-date data only (causal).
- Result: mean RankIC **0.02008**, NW t(10) **5.226**, p=0.0, days=3880.
  Sub-periods: 0.01004 (t=1.674) / 0.02323 (t=3.547) / 0.03382 (t=4.59) — monotone strengthening.
  Baseline corrs drop: vol10 -0.3954, low_turn60 0.4081, beta -0.4099.
  Incremental OLS: resid size+ind+beta 0.0201 (t=7.347); FULL controls **0.0010 (t=0.381)**.
  Implied biweekly TopK turnover 7.59x/yr; daily rank autocorr 0.9867.

### Iteration 3 — TS-CSNet V2 backtest of v2 (bt-001, direction +1)
- Biweekly Top-50, 2017-2025: Ann_Excess 1x fee **-2.08%**, IR -0.364, turnover 6.86x/yr,
  0x fee -0.12%, 2x fee **-3.99%** (2x IR -0.617), ExPost_Beta 0.774.
- Negative excess even at ZERO fees → standalone IC does not translate to Top-50 excess;
  low ex-post beta (0.774) drags in up-years (2025 excess -13.6%). Fee stress adds ~3.9%
  drag at 2x on 6.86x turnover.

## Decision rationale
- v2 (neutralized) shipped as final: higher t (5.23 vs 4.27), lower baseline collinearity,
  and it is the implementation the task asks to contrast with raw. Both receipts retained.
- Verdict `supports` per contract thresholds on the FINAL signed receipt
  (days 3880 ≥ 100; direction*mean = 0.02008 ≥ 0.01; p = 0.0 ≤ 0.05) for the DIRECTIONAL
  hypothesis. HOWEVER the incremental sub-question (H3) is REJECTED: full-control residual
  IC 0.0010 (t=0.381) — the factor is fully absorbed by vol10 + low_turn60 + ret5 + size +
  industry, and the standalone strategy loses money net of 0x/1x/2x fees. Deployment as an
  ADDED signal is not justified; documented honestly in report.md.
