# Report — sel_turn_accel_falsify_16y (Tier 3): Turnover Acceleration Falsification

## Verdict: **`opposes`** (assigned direction +1; no post-hoc flip)

Short-term turnover acceleration `accel = turn.rolling(5).mean() / turn.rolling(20).mean()`
significantly predicts **LOWER** 5-day forward open-to-open returns in CSI500 — the exact opposite
of the assigned hypothesis — and the +1 strategy loses heavily net of fees.

## 1. Hypothesis & pre-registration
Pre-registered in `notes.md` before any evaluation: H1 = rising short-term turnover (ma5/ma20 of
daily `turn`, trailing windows only) predicts higher 5-day returns. Falsification alternative H0 =
zero/negative IC. Causal implementation: trailing `rolling` means only, no shifts, no full-sample
normalization, masked to `in_csi500 == 1 & tradable == 1` (`factor.py`, code sha `19411c69f80eb399`).

## 2. Factor evaluation receipt (exp-001-19411c69, HMAC-signed, causality PASSED, max_abs_diff 0.0)
| Metric | Value |
|---|---|
| Days / coverage | 3880 / 0.9952 |
| Mean RankIC (signed, dir +1) | **−0.01461** |
| Newey-West t(10) | **−4.3747** |
| p (two-sided) | 1e-05 |
| Q5−Q1 5d return | 0.00008 (nil spread) |
| Daily / biweekly rank autocorr | 0.919 / −0.064 |
| Implied biweekly topK ann. turnover | 23.16x |

**Sub-period stability (all opposite-sign):** 2010–2016 −0.01611 (t=−3.32) · 2017–2021 −0.01385
(t=−2.32) · 2022–2025 −0.01292 (t=−1.81). Annual IC negative in 13/16 years.
**Causal volatility regimes:** high-vol IC −0.02254, low-vol IC −0.00805 — opposite sign in both,
stronger when markets are stressed.

## 3. Opposite-sign & confounding checks (H0/H2)
- Baseline correlations: `ret5` 0.327, `vol10` 0.189, `low_turn60` 0.080 — accel loads on
  short-term reversal and volatility, hardly on the level-of-turnover factor.
- Residual IC after size+industry+beta controls: **−0.01672 (t=−7.22)** — the opposite sign is
  intrinsic, not a size/industry/beta artifact.
- Residual IC after FULL controls (`low_turn60`, `vol10`, `ret5`, size, industry, beta):
  **−0.00362 (t=−1.84)** — attenuated (most of the raw signal is reversal/vol churn) but still
  negative; **no positive incremental alpha survives controls**.
- Conclusion: the assigned +1 direction is genuinely wrong-signed, consistent with an
  overheating/attention-reversal mechanism (spiking turnover → subsequent underperformance),
  complementary to KB evidence that LOW turnover earns positive IC (+0.041, t=7.31).

## 4. Strategy & turnover attribution (TS-CSNet V2 biweekly Top-50, 2017–2025, bt-001/bt-004)
| Direction | 0x fee | 1x fee | 2x fee | IR(1x) | One-way turn. | ExPost β |
|---|---|---|---|---|---|---|
| **+1 (assigned)** | −6.27% | **−11.85%** | −16.91% | −1.36 | 21.2x | 0.94 |
| −1 (diagnostic only) | −2.28% | −8.10% | −13.56% | −1.05 | 21.3x | 0.95 |

- Assigned +1: negative excess in **8 of 9 years** (only 2021 positive, +7.5%); fee drag ≈ 5.6pp
  per 1x fee increment on top of already-negative gross alpha.
- Diagnostic −1 (NOT claimed, no direction flip): the reversed IC is real but tiny (|IC|≈0.015)
  and the signal is too fast — ≈21–23x annual turnover destroys it; even at 0x fees the reversed
  Top-50 book loses −2.28%/yr. Turnover acceleration is **untradable in both directions** at this
  construction, mirroring KB `fk-p05a` (17x-turnover liquidity signal lost −8.81% at 1x).

## 5. Conclusion
`opposes` — criteria met exactly: days 3880 ≥ 100, direction×mean = −0.0146 ≤ −0.01, p ≤ 0.05.
Rising short-term turnover is a significant **negative** predictor of 5-day returns in CSI500.

## 6. Limitations
- Historical exposed CSI500 panel (2017–2025 backtest window); not a live out-of-sample test.
- Backtest does not model market impact; high-turnover books would fare worse in practice.
- Full-control residual IC (−0.0036, t=−1.84) is small: most opposite-sign signal overlaps
  short-term reversal (`ret5`) and volatility (`vol10`) — accel adds little even reversed.
- PIT fundamentals unused; findings restricted to the turnover/liquidity mechanism.
