# Tier 2 Validation Report — Trailing 20-Day Amihud Illiquidity (direction +1)

**Task**: `rsi_val_amihud_inc` · Panel: real 16y (2009–2025, 4130 days × 1681 stocks) · Verdict: **supports (standalone) / rejects (incremental & cost survival)**

## 1. Hypothesis

Trailing 20-day Amihud illiquidity `ILLIQ_t = mean_{k=0..19}(|ret1_{t-k}| / amount_{t-k})` predicts **higher** 5-day forward open-to-open returns (illiquidity premium), and — the core Tier-2 question — adds **incremental** predictive power beyond `log(float_mv)`, `low_turn60`, and PIT `industry_id`. Implementation is strictly causal: past-only returns, 20-day trailing window ending at t, no full-sample statistics, NaN outside `in_csi500==1 & tradable==1`. Causality check passed (max_abs_diff = 0.0).

## 2. Standalone evidence (signed receipt exp-001-3e0dc0d5, factor.py = log Amihud20)

| Metric | Value |
|---|---|
| RankIC mean | **+0.02879** |
| Newey-West t(10) | **6.418** (p ≈ 0.000, two-sided) |
| Days / coverage | 3880 / 99.6% |
| Q5−Q1 5d return | +0.22% |
| Sub-periods | 2010–16: +0.0436 (t=7.52) · 2017–21: +0.0139 (t=1.59, ns) · 2022–25: +0.0214 (t=2.25) |
| Annual IC | positive 13/16 years; only 2017 (−0.002), 2019 (−0.001), 2024 (−0.010) negative |
| Vol regimes | high-vol 0.0275 / low-vol 0.0299 — stable |

The standalone illiquidity premium is real, positive-signed, and statistically robust.

## 3. Incremental evidence — **fails**

- Amihud20 cross-sectional rank correlations: **−0.54** vs `log_float_mv`, **+0.55** vs `low_turn60`, −0.36 vs `mom_230_20` — it is substantially a small-size / low-turnover proxy.
- Receipt OLS residual IC: vs size+industry+beta: 0.0240 (t=9.28); vs **full controls (low_turn60, vol10, ret5, size, industry): 0.0012 (t=0.60, ns)**.
- Dedicated diagnostic (`factor_resid.py`, receipt exp-002-2af4a365): Amihud20 residualized per-date against the task's exact control set (log float_mv + trailing-60d turnover + industry FE) → RankIC **+0.00125 (t=0.59, p=0.555)**; late period mildly negative (−0.0077, t=−1.84).

**Conclusion: once size, turnover, and industry are controlled, Amihud contributes essentially nothing.** The two independent residual tests (host-side full-control and my exact-control-set diagnostic) agree.

## 4. Strategy & turnover attribution (bt-001, TS-CSNet V2 biweekly Top-50, 2017–2025)

| Fee stress | Ann_Excess | IR |
|---|---|---|
| 0x | +1.50% | — |
| 1x | **−0.08%** | −0.019 |
| 2x | −1.64% | −0.192 |

One-way turnover **542%/yr** (implied biweekly top-K turnover 6.36): illiquid names churn fast, and the thin 1.5% gross edge is fully consumed at 1x fees. Yearly excess is erratic (2022: +30.1%; 2024: −13.2%; ExPost_Beta 0.89). **The high-illiquidity top decile does not survive realistic transaction costs.**

## 5. Honest conclusions & limitations

1. **Standalone**: Amihud20 is a strong, robust positive predictor of 5-day returns (verdict bar met: days≥100, direction·mean = 0.0288 ≥ 0.01, p≤0.05).
2. **Incremental**: **no** — fully absorbed by `log(float_mv)` + `low_turn60` + `industry_id` (residual IC ≈ 0.001, t<1). Any production use should simply condition on size/turnover rather than add Amihud.
3. **Economic**: **no** — negative net-of-1x-fees excess at 542% annual turnover.
4. Limitations: my 60d turnover proxy may differ from the host's `low_turn60` definition (residual still correlates 0.31 with it), but the host's own full-control residual (0.0012, t=0.60) confirms the null. Backtest caveat per receipt: no market-impact modeling — real costs for illiquid names would be *worse* than 1x/2x fixed fees, strengthening the negative cost conclusion. Mid-period (2017–21) standalone IC is insignificant (t=1.59), so even the standalone premium is regime-dependent.
