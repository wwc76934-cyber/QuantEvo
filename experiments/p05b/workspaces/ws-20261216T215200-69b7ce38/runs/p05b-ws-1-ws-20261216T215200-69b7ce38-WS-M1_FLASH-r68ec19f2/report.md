# Research Report: 中证500低换手因子的长期增量信息及其对指数增强的价值

**Task**: ws-20261216T215200-69b7ce38 (Tier 4) · Direction: 1 · Panel: real_16y CSI500, 2009-01-05 → 2025-12-31 (4,130 days, 1,681 stocks) · Final receipt: `exp-002-ddfa36e1` (factor_code_sha256 `ddfa36e1e127f91d`, verified against file)

## 1. Hypothesis

**H1**: A composite low-turnover factor — (a) low 60-day mean log-turnover *level*, (b) low 60-day turnover *volatility* (attention stability), (c) *cooling* short-term turnover (turn₅/turn₆₀ ratio, inverted) — positively predicts 5-day forward returns in CSI 500 **and retains positive incremental IC after full baseline controls** (ret5, vol10, low_turn60, mom_230_20, log_float_mv, rolling_beta60, industry).

Motivation from KB: a verified prior study (`fb107722`) showed a pure turnover-level factor loses significance after the `low_turn60` control (resid IC 0.0037, t=1.88), and a verified falsification (`fk-p05a`) showed short-window liquidity spikes decay post-2021 and die after fees — recommending longer-horizon turnover stability as the next direction.

## 2. Final receipt metrics (exp-002-ddfa36e1, direction=1)

| Metric | Value |
|---|---|
| Days / coverage | 3,880 / 0.9945 |
| **Mean RankIC** | **0.05661** (NW t(10) = 10.82, p ≈ 0) |
| Q5−Q1 5d return | 0.282% |
| Sub-period IC | 2010–16: 0.0565 (t=8.54) · 2017–21: 0.0551 (t=6.23) · **2022–25: 0.0588 (t=4.35)** |
| Annual IC | Positive in **all 16 years** (min 0.021 in 2025, max 0.088 in 2016) |
| Causal regimes | high-vol 0.0525 / low-vol 0.0600 — both positive |
| Causality prefix check | **PASSED** (max_abs_diff 0.0, 0 NA-mismatch cells) |
| Implied biweekly topK turnover | 9.59x |

**Incremental value (the core question)**: cross-sectional OLS residual IC after size+industry+beta: 0.0528 (t=17.28). After **full controls including low_turn60, vol10, ret5**: **resid IC 0.02179 (NW t = 8.942)**. This is ~6× the pure-level factor's full-control IC recorded in KB (0.0037, t=1.88), confirming that turnover *stability* and *cooling* carry long-term incremental information beyond the turnover level that baselines already capture. Baseline rank correlations: low_turn60 0.898, vol10 −0.534, beta60 −0.365, size 0.149, ret5 −0.066.

## 3. Iterations & controls (all signed)

| Variant | Raw IC (t) | Full-ctrl resid IC (t) | Implied turnover | 0x / 1x / 2x fee excess | Backtest turnover |
|---|---|---|---|---|---|
| v1: 0.5/0.3/0.2 (`exp-001`) | 0.0536 (9.96) | 0.0208 (8.55) | 7.87x | +3.29% / **+0.95%** / −1.33% (`bt-003`) | 7.99x |
| **v2: 0.35/0.4/0.25 (`exp-002`) — FINAL** | **0.0566 (10.82)** | **0.0218 (8.94)** | 9.59x | +3.63% / +0.79% / −1.98% (`bt-001`) | 9.72x |
| v3: v2 + 5d EMA (`exp-003`) | 0.0504 (9.32) | 0.0186 (7.48) | 6.90x | +2.78% / +0.78% / −1.17% (`bt-004`) | 6.85x |

- **v2 vs v1**: rebalancing toward stability/cooling raised both raw and full-control residual IC and cut low_turn60 correlation (0.95→0.90) — adopted per pre-registered rule (higher resid IC, raw IC ≥ 0.03, no sub-period flip).
- **v3 (smoothing)**: cut turnover 28% and improved 2x-fee stress, but 1x-fee excess did not improve (0.78% vs 0.79%) → pre-registered adoption condition failed; rejected. Documented as a lower-turnover alternative.

## 4. Strategy & turnover attribution (H3 — partially supported)

Biweekly Top-50 TS-CSNet V2, 2017–2025 (`bt-001`): gross excess **+3.63%**, **+0.79% at 1x fee** (IR ≈ 0, Sharpe 0.24, ExPost_Beta 0.69), **−1.98% at 2x fee**; turnover 9.72x — well below the 17x that made the falsified KB liquidity factor net-negative (−8.81%). Yearly attribution: strong positive excess in 2018 (+8.7%), 2022 (+19.7%), 2023 (+7.0%), 2024 (+8.5%); large drag in 2020 (−11.9%) and 2025 (−15.0%) — growth/momentum-led markets where low-attention stocks lagged despite positive full-period IC. **Conclusion**: the factor is a genuine, cheap-to-trade alpha source that survives normal costs, but its standalone Top-50 net edge is modest and fee-fragile; its best use in index enhancement is as a component/risk-tilt in a multi-factor blend (its −0.53 corr with vol10 and −0.37 with beta suggest diversification value), not as a standalone signal.

## 5. Verdict

**supports** — days 3,880 ≥ 100; direction × mean = +0.0566 ≥ 0.01; p ≈ 0 ≤ 0.05; incremental evidence consistent with hypothesis (full-control resid IC 0.0218, t=8.94).

## 6. Honest limitations

1. **Exposed historical panel**: 2009–2025 CSI500 data was visible during iteration (3 evaluate trials, 4 backtests); not an out-of-sample blind test. 2025 IC is the weakest year (0.021), and the strategy's 2025 excess is −15% — possible regime weakening.
2. **Fee fragility**: net excess turns negative at 2x fees for every variant; market impact is not modeled.
3. **Residual overlap**: corr 0.90 with the low_turn60 baseline means part of the raw IC is level-driven; the incremental claim rests on the OLS residual IC (0.0218), which is estimator-dependent.
4. **Strategy-level vs IC-level mismatch**: strong IC ≠ strong net Top-50 performance (concentration risk in 50 names; 2020/2025 style drawdowns).
5. Fundamentals (roe, np_yoy, etc.) were not used; a quality×low-turnover interaction is untested here.
