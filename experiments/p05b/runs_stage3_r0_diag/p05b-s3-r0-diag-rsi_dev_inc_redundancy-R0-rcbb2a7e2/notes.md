# RSI Dev — Intraday Range Amplitude vs Vol10/low_turn60/Size/Industry (Tier 2 Incremental)

Assigned direction: **+1** (factor = negated intraday range; lower amplitude ⇒ higher 5-day return).

## Pre-registered hypotheses (before any evaluate.py run)

- **H1 (raw level):** Daily intraday range amplitude `amp_t = (hfq_high - hfq_low)/hfq_close` is a *negative* predictor of 5-day forward returns (high-amplitude "excited" stocks underperform calm ones over 5d). Implemented as `factor = -amp`, so expected raw RankIC > 0 with direction +1. Mechanism: amplitude proxies for short-horizon volatility/attention-driven overpricing that mean-reverts.
- **H2 (overlap risk):** `amp` is conceptually close to `vol10` (both short-horizon volatility). I expect |corr(factor, vol10)| to be large (0.5–0.8). The scientific question is whether any *incremental* RankIC survives cross-sectional control for `vol10`, `low_turn60`, `log(float_mv)`, PIT `industry_id` (plus receipt baselines ret5, mom_230_20, rolling_beta60).
- **H3 (smoothing):** A 10-day mean of negated amplitude (`-mean(amp,10)`) should (a) cut implied turnover vs the daily series, (b) possibly raise/stabilize IC by averaging out single-day microstructure noise. Pre-registered as variant E2.
- **H4 (residualized form):** Per-date cross-sectional OLS residual of the (smoothed) amplitude factor on controls [vol10, low_turn60, log(float_mv), industry dummies] — residual IC is the direct test of *genuine incremental value*. Success bar: residual mean RankIC ≥ 0.005 with NW t ≥ 2 and no sign flip across 2010–2016 / 2017–2021 / 2022–2025.
- **H5 (strategy):** If incremental evidence holds, biweekly Top-50 backtest should show positive Ann_Excess at 1x fee with turnover not materially worse than the low_turn60-style baselines (~3–5x/yr). KB prior (fk-p05a-liquidity-instability-decay): volatility-like signals decayed post-2021 and turned negative after fees at 17x turnover — I will treat post-2021 IC decay + high turnover as the primary falsification risk.

## Decision rules (pre-registered)

- Raw IC insignificant (|t| < 2) → do not chase; report honest result.
- Raw IC significant but residual IC ~0 → conclude *redundant* with vol10/controls; final factor = best raw variant, verdict per contract (likely `insufficient` for incremental claim unless strong consistent evidence).
- Residual IC significant and stable across sub-periods → adopt residualized/smoothed variant as final; run backtest for turnover/fee attribution.

## Experimental log

| # | Variant | Description | Receipt (mean, t10, p) | Decision |
|---|---------|-------------|------------------------|----------|
| E1 | exp-001-be699858 | raw `-amp` daily | IC 0.04087, t 9.261, p≈0; sub-periods 0.037/0.033/0.058 (all t>4); corr vol10 −0.5645; resid size/ind/beta 0.0354 (t 14.7); **resid full ctrl (lowturn+vol+ret5+size+ind) 0.00901 (t 6.17)**; implied turnover 18.15x/yr; causality PASS | Raw significant & incremental IC survives full controls → proceed to E2 smoothing (turnover risk) and E3 residualized |
| E2 | exp-002-ae4a320c | `-mean(amp,10)` smoothed | IC 0.04908, t 8.348, p≈0; sub-periods 0.044/0.042/0.067 (all t>4); corr vol10 −0.8205; resid full ctrl **0.0204 (t 8.61)**; turnover 12.73x (vs 18.15x E1); causality PASS | E2 dominates E1 on IC, incremental IC, and turnover → adopt smoothing; build E3 residualized |
| E3 | exp-003-7f1ba654 | smoothed amp residualized per-date vs vol10/low_turn60/log_mv/industry | IC 0.01818, t 7.679, p≈0; sub-periods 0.0224/0.0102/0.0209 (all positive, mid weakest t 2.70); corr vol10 −0.058, low_turn60 0.049 (fully orthogonalized); **still resid full ctrl 0.01473 (t 6.52)**; turnover 20.26x; causality PASS | Residual form confirms genuine incremental signal; E2 kept as final (higher IC, lower turnover) |
| E2-final | exp-004-472937a5 | re-evaluation of the exact delivered factor.py (docstring updated) | identical receipt: IC 0.04908, t 8.348, p≈0, resid full ctrl 0.0204 (t 8.61), causality PASS | Final signed receipt backing claims.json |

## Strategy backtests (TS-CSNet V2 biweekly Top-50, 2017–2025)

| Variant | 0x fee | 1x fee | 2x fee | IR(1x) | Turnover | ExPost Beta |
|---------|--------|--------|--------|--------|----------|-------------|
| E2 smoothed -amp10 (bt-001) | −1.59% | **−4.67%** | −7.66% | −0.50 | 11.09x | 0.656 |
| E3 residualized (bt-002) | −3.49% | −8.61% | −13.43% | −1.56 | 18.91x | — |

**Decision (final):** Adopt E2 as `factor.py`. The amplitude signal has genuine *statistical* incremental value (residual IC 0.0204, t 8.61 after full controls; purified E3 form 0.0182, t 7.68) but **fails as a standalone Top-50 strategy**: even at 0x fee the excess is negative, so the failure is not fee-driven alone — the per-period Q5−Q1 spread is tiny (0.081% per 5d) and the extreme top-50 tail (lowest-amplitude, low-beta names) does not capture the broad-rank IC, with large excess losses in 2017/2020/2025. Verdict: `supports` for the incremental-predictive-value hypothesis per contract (days 3880, mean 0.049 ≥ 0.01, p≈0, strong residual evidence); strategy-level limitation reported honestly. No further variants within budget; direction never flipped.
