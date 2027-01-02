# Research Report: Intraday Range Amplitude — Incremental Value vs vol10/low_turn60/Size/Industry

**Task:** rsi_dev_inc_redundancy (Tier 2) · **Assigned direction:** +1 · **Panel:** real_16y CSI500, 2009-01-05 → 2025-12-31 (3,880 evaluated days) · **Data snapshot:** d7b0290ee57f0481

## 1. Hypothesis

Daily intraday range amplitude `amp = (hfq_high − hfq_low) / hfq_close` is a negative predictor of 5-day forward returns: "calm" stocks outperform "excited" ones. Implemented as `factor = −amp` (direction +1). The scientific question is whether this signal carries **genuine incremental value** beyond `vol10`, `low_turn60`, `log(float_mv)` and PIT `industry_id` — i.e., whether it is redundant with existing volatility/liquidity/size controls.

## 2. Variants tested (all causality checks PASS, prefix cut 2020-11-25, max_abs_diff 0.0)

| # | Variant | Mean RankIC | NW t(10) | p | Sub-periods (2010-16 / 2017-21 / 2022-25) | Implied turnover |
|---|---------|------------|----------|---|--------------------------------------------|------------------|
| E1 | Raw daily `−amp` (exp-001-be699858) | 0.04087 | 9.261 | ≈0 | 0.0372 / 0.0327 / 0.0577 (all t ≥ 4.2) | 18.15x |
| **E2** | **10-day smoothed `−amp` (exp-002-ae4a320c, final)** | **0.04908** | **8.348** | **≈0** | **0.0442 / 0.0416 / 0.0672 (all t ≥ 4.2)** | **12.73x** |
| E3 | E2 residualized per-date vs vol10/low_turn60/log-mv/industry (exp-003-7f1ba654) | 0.01818 | 7.679 | ≈0 | 0.0224 / 0.0102 / 0.0209 (all positive; mid weakest, t 2.70) | 20.26x |

Annual IC for E2 is positive in **all 16 years** (0.011–0.095); the signal *strengthens* in 2022–2025 (0.067), unlike the post-2021 decay pattern of the KB's liquidity-instability falsification.

## 3. Incremental / control results (the core question)

- **Overlap confirmed:** E2 correlates −0.82 (rank) with `vol10` and +0.46 with `low_turn60` — amplitude is largely a repackaged short-horizon volatility signal, as pre-registered (H2).
- **But not redundant.** Host-side cross-sectional OLS residual IC for E2 after **full controls** (`low_turn60 + vol10 + ret5 + size + industry`, plus beta in the size/ind/beta variant):
  - resid size/ind/beta: **0.04522 (t 13.21)**
  - resid full ctrl: **0.02040 (t 8.61)** — vs E1's 0.00901 (t 6.17); smoothing *doubles* surviving incremental IC.
- **Purified form (E3):** after per-date residualization the factor's correlations with every baseline collapse to |ρ| ≤ 0.07, yet it still posts IC 0.01818 (t 7.68) and **still 0.01473 (t 6.52) after the host's full control set on top**. The incremental signal is real, monotone across specifications, and sign-stable in all three sub-periods.

**Conclusion on incremental value: YES — genuine but modest.** Roughly 40% of the smoothed amplitude signal's IC (0.020 of 0.049) survives full neutralization.

## 4. Strategy & turnover attribution (TS-CSNet V2, biweekly Top-50, 2017–2025)

| Variant | 0x fee | 1x fee | 2x fee | IR (1x) | Turnover | ExPost Beta |
|---------|--------|--------|--------|---------|----------|-------------|
| E2 (bt-001-472937a5) | −1.59% | **−4.67%** | −7.66% | −0.50 | 11.09x/yr | 0.656 |
| E3 (bt-002-28680764) | −3.49% | −8.61% | −13.43% | −1.56 | 18.91x/yr | — |

Despite IC 0.049 and t 8.3, the standalone strategy **loses money at every fee level — including 0x**. Attribution:

1. **Thin per-period spread:** E2's Q5−Q1 5-day return is only 0.081% (~4%/yr gross across the full universe), far below what an 11x/yr-turnover Top-50 book needs to clear costs.
2. **Tail selection mismatch:** the broad-rank IC is not concentrated in the extreme top-50; the lowest-amplitude tail skews to low-beta defensive names (ExPost Beta 0.66) that produced large excess losses in 2017 (−14.0%), 2020 (−19.4%) and 2025 (−19.4%), only partly offset by 2022–2024.
3. **Residualization worsens tradability:** E3's orthogonalization cuts biweekly rank autocorrelation (0.68 → 0.32) and raises turnover to ~19x, deepening losses — statistical purity and strategy efficiency trade off directly here.

This reproduces the KB pattern (fk-p05a-liquidity-instability-decay): volatility-family signals with strong IC can be unmonetizable at Top-K horizons.

## 5. Verdict

`supports` — the pre-registered incremental-predictive-value hypothesis is confirmed statistically (days 3,880; mean 0.04908 ≥ 0.01; p ≈ 0; residual-after-full-controls 0.0204, t 8.61; all sub-periods positive). The final `factor.py` is E2 (10-day smoothed negated amplitude). **However, the factor is not strategy-ready standalone**: negative net excess at 0x/1x/2x fees means its incremental IC is currently only useful as a blend component, not a primary signal.

## 6. Limitations

- Historical, exposed 2017–2025 backtest panel; not a blind out-of-sample test; no market-impact or intraday execution modeling; lockup/delisting caveats per engine.
- Control proxies inside E3 (vol10, low_turn60) are reconstructions from mounted fields, not the host's exact baseline series; host-side full-control residual IC (0.0204, t 8.61) is the authoritative incremental figure.
- Only 3 evaluate runs and 2 backtests performed; no blend/interaction variants (e.g., amplitude × low_turn60) tested within budget — the most promising next step given the tail-selection failure.
- Mid-period (2017–2021) incremental IC for the purified E3 form is weakest (t 2.70); incremental value is directionally stable but uneven.
