# Research Notes — rsi_dev_inc_redundancy (Tier 2, Incremental Information & Neutralization)

## Assigned direction: +1
Factor under study: intraday range / high-low amplitude volatility
`amp_t = (hfq_high - hfq_low) / hfq_close`, **negated** so LOWER amplitude predicts HIGHER 5-day returns.

## Pre-registered hypotheses (written BEFORE any /evaluate.py run)
- **H1 (raw):** Negated daily amplitude has positive 5-day RankIC in the CSI500 active universe
  (calm stocks outperform high-amplitude stocks short-term). Expected magnitude modest (|IC| ~ 0.01–0.03).
  Risk: heavily correlated with `vol10` (both are volatility measures) → likely largely redundant.
- **H2 (incremental):** After cross-sectional residualization against `vol10`, `low_turn60`,
  `log(float_mv)`, and PIT `industry_id`, the residual IC drops substantially. Genuine incremental
  value exists only if residual IC remains ≥ ~0.01 with |t| ≥ 2 and is stable across sub-periods.
- **H3 (turnover):** Daily amplitude is noisy → high implied turnover. A 10-day smoothed amplitude
  should retain most IC with materially lower turnover, consistent with KB lesson (fk-p05a:
  high-turnover liquidity factor decayed post-2021 and failed after fees).
- **H4 (stability):** If any effect exists, expect decay in 2022–2025 (crowded low-vol/low-turnover
  space), mirroring KB falsification patterns.

## Experimental plan
1. V1 raw: `-(high-low)/close`, masked to `in_csi500==1 & tradable==1`. → /evaluate.py
2. V2 smoothed: 10-day trailing mean of amplitude, negated (causal rolling mean). → /evaluate.py
3. V3 controlled: V2 residualized per-date cross-sectionally on vol10, low_turn60,
   log(float_mv), industry one-hots (same-date data only → causal). → /evaluate.py
4. Run /tools/backtest.py on the best variant for strategy/turnover attribution.
5. Decide verdict honestly; finalize claims.json, report.md.

## Experimental log
- [Step 0] Inspected /data/schema.json (real_16y panel, 2009-01-05 → 2025-12-31, 4130 days, 1681 stocks).
  KB query: low_turn60 standalone IC 0.0407 (t=7.3) is the dominant baseline; liquidity-instability
  factor falsified post-2021 with 17x turnover. Amplitude must beat these hurdles incrementally.

- [Step 1 / exp-001] **V1 raw** `-(high-low)/close`: RankIC **0.04087** (t=9.261, p≈0), days 3880.
  Sub-periods: 0.0372 / 0.0327 / 0.0577 (all t≥4.2). Corr vol10 **-0.5645**, low_turn60 0.3199.
  Full-ctrl residual IC **0.00901** (t=6.172). Turnover **18.15x**. → Strong standalone, but ~half
  of the signal is vol10/turnover proxy; H1 confirmed, H2 partially (small resid).

- [Step 2 / exp-002] **V2 smoothed 10d**: RankIC **0.04908** (t=8.348), turnover **12.73x** (↓ from 18.15),
  daily autocorr 0.98. Sub-periods 0.0442 / 0.0416 / 0.0672. Corr vol10 -0.8205 (even more redundant).
  Full-ctrl residual IC **0.02040** (t=8.613) — smoothing *raised* incremental content by stripping
  transitory noise shared with vol10/ret5. H3 supported.

- [Step 3 / exp-003] **V3 controlled (10d smoothed, residualized vs vol10/low_turn60/log_mv/industry)**:
  RankIC **0.01818** (t=7.679, p≈0), coverage 0.996. All baseline corrs ≈0 (max |0.069|).
  Sub-periods: 0.02236 (t=6.0) / 0.01021 (t=2.7) / 0.02089 (t=4.3) — positive in all three.
  Host-side extra-strict residual (adds ret5 + rolling_beta60): **0.01473** (t=6.515).
  Turnover **20.26x** (residualization re-injects ranking noise). H2 confirmed: genuine but modest
  incremental value. H4 refuted: no late-period decay (2022-25 is strongest).

- [Step 4 / exp-004] **V4 controlled 20d-smoothed**: RankIC 0.01582 (t=6.069), turnover 18.27x,
  mid-period t=1.76 (n.s.). Strictly dominated by V3 → discarded.

- [Step 5 / bt-001] **Backtest V3 (controlled)**, TS-CSNet V2 biweekly Top-50, 2017-2025:
  Ann_Excess 1x fee **-8.61%**, IR -1.56, turnover **18.91x**, 0x: -3.49%, 2x: -13.43%,
  ExPost_Beta 0.963. Negative even without fees → residual incremental signal does NOT monetize
  as a standalone concentrated strategy.

- [Step 6 / bt-002] **Backtest V2 (smoothed raw)** for comparison: Ann_Excess 1x **-4.67%**, IR -0.50,
  turnover **11.09x**, 0x: -1.59%, ExPost_Beta 0.656. Still negative net; defensive tilt (beta 0.66)
  but 2017/2020/2025 excess drawdowns kill it. Confirms the IC edge is not Top-50-monetizable.

## Decision rationale
- **Final factor = V3** (10d smoothed + full residualization). Rationale: the research question is
  *incremental* value; V3 is the only form that (a) keeps all baseline correlations ≈0, (b) retains
  clean significance (t=7.68, p≈0), (c) stays positive-significant in every sub-period. V4 dominated.
- **Verdict: supports** — mean 0.01818 ≥ 0.01, p≈0, days 3880; plus host-side stricter residual
  0.01473 (t=6.52). But honestly qualified: increment is SMALL (≈45% of raw IC survives full
  neutralization) and NOT monetizable standalone (negative net excess at 0x/1x/2x fees, 19x turnover).
  Best use: auxiliary diversifier inside a multi-factor composite, not a standalone alpha.
