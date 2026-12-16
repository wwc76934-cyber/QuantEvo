# Research Report — 20-Day Volume-Surge Factor: Incremental Value & Falsification

**Task:** synth_inc_falsify (Tier 2) · **Panel:** synthetic, 2021-01-04 → 2021-12-31, 260 days × 60 stocks · **Label:** 5-day open-to-open forward return (host-side) · **Assigned direction:** +1

## Hypothesis (pre-registered)
A 20-day volume-surge signal — log( mean turnover over the last 20 trading days ÷ mean turnover over the prior 60 days, days t−79..t−20 ) — predicts **higher** 5-day forward returns, and retains **incremental** power beyond the standard controls `low_turn60` (60d mean turnover) and `vol10` (10d realized volatility). Hypotheses, decision rules, and the no-sign-flip guard were written in `notes.md` before any evaluation run.

## Final factor (`/workspace/factor.py`, receipt exp-003-38e68678, HMAC 0cde5bba…)
Per-date cross-sectional OLS residual of the raw surge on z-scored turn60 and vol10, computed causally (rolling windows ending at t only; universe mask `in_csi500==1 & tradable==1`). Causality check **passed** (prefix cut 2021-09-15, max_abs_diff 0.0, 0 NA mismatches).

## Exact signed receipt metrics (direction +1)
| Metric | Value |
|---|---|
| Mean RankIC | **−0.06394** |
| Newey-West t(10) | **−3.0384** (p = 0.00238) |
| Days / coverage | 194 / 1.00 |
| Q5−Q1 5d return | −0.539% |
| Sub-period IC (1st / 2nd half) | −0.05374 / −0.07414 (both negative) |
| Causal regimes (high-vol / low-vol IC) | −0.08186 / −0.0045 |
| Full-control residual IC (lowturn, vol, ret5, size, industry, beta) | **−0.05405** (t = −2.835) |
| Baseline rank corrs | low_turn60 −0.0029, vol10 −0.0143, ret5 −0.0729, log_float_mv −0.0328, beta −0.0903 |
| Implied biweekly Top-K annual turnover | 6.76x |

## Incremental / control analysis
- **Raw variant (exp-001):** RankIC −0.05866 (t = −2.78, p = 0.0054) — already significantly opposite to the assigned +1 direction.
- **Residualized variant (final):** RankIC −0.06394 (t = −3.04). Residualizing against in-panel turn60 and vol10 did **not** attenuate the effect, because the surge is nearly orthogonal to both controls (rank corrs −0.003 / −0.014). The negative signal is therefore **not** just a repackaging of the low-turnover or low-volatility anomalies — it is independently anti-predictive.
- **Host-side full-control OLS** (adds ret5, size, industry, beta): residual IC −0.05405 (t = −2.835). No incremental positive power survives any control set.
- **Stability:** negative in both halves of the sample and concentrated in causal high-volatility regimes (−0.082), consistent with volume spikes marking attention-driven overpricing that mean-reverts over 5 days.

## Strategy & turnover attribution (bt-002, biweekly Top-20, direction +1)
Ann_Excess **−16.89%** at 1x fee (IR −2.63, MaxDD −12.0%, ex-post beta 0.893); 0x fee −15.11%, 2x fee −18.64%; one-way turnover 7.03x. The strategy loses **gross** (0x), so this is signal failure, not cost failure — and the 6.8–7.0x turnover compounds the damage under fees. This mirrors the KB's verified falsification of short-horizon liquidity-spike factors (17x turnover, decaying controlled IC) and contrasts with `low_turn60`'s strong standalone IC (≈0.041, t≈7.3).

## Verdict: **opposes**
The signed evidence is statistically significant in the **opposite** direction of the assignment (direction × mean = −0.064 ≤ −0.01, p = 0.0024 ≤ 0.05). No post-hoc sign flip was applied; the assigned direction is reported as falsified on this panel.

## Limitations
- Single synthetic panel (2021, 60 stocks, 194 evaluable days); results may not transfer to the real CSI500 panel, though they align with prior real-panel falsifications of turnover-spike factors.
- 5-day horizon only; longer-horizon behavior of the surge residual (e.g., 20–60d) untested here.
- Residualization uses two controls computed in-panel; the host-side full-control OLS mitigates but cannot fully rule out unobserved confounders.
- Biweekly Top-20 backtest on a negative-IC factor is confirmatory rather than exploratory; no execution/liquidity simulation beyond fee stress.
