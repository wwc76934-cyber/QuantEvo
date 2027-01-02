# Falsification Report — dev_falsify_volshock_16y

## Verdict: **opposes** (assigned direction +1 retained; no post-hoc flip)

## Hypothesis
Short-term 2-day price-volume momentum, `PVOL2 = (close/close.shift(2) − 1) × (volume / volume.rolling(20).mean())`, direction **+1**, was hypothesized to predict HIGHER 5-day open-to-open returns in CSI500. Implemented in `factor.py` (strictly causal: shift(2) + trailing 20d mean known at t close; masked to `in_csi500==1 & tradable==1`).

## Exact signed receipt (exp-001-f06c2613, causality PASSED, cut 2020-11-25, max_abs_diff 0.0)
| Metric | Value |
|---|---|
| Mean RankIC | **−0.03197** |
| Newey-West t(10) | **−9.41** |
| p (two-sided) | ≈ 0.00 |
| Days / coverage | 3880 / 99.9% |
| Q5 − Q1 5d return | −0.28% |
| Implied biweekly top-K ann. turnover | 22.2x |

Direction × mean = −0.032 ≤ −0.01 with p ≤ 0.05 → meets the **opposes** contract.

## Falsification attribution (all four pre-registered checks)
1. **Opposite sign — CONFIRMED.** The signal predicts LOWER 5-day returns. The volume-ratio multiplier fails to convert A-share 2-day reversal into momentum; Q5−Q1 = −0.28% per 5 days.
2. **Redundancy — PARTIAL, but not exculpatory.** Rank corr vs `ret5` = 0.543 (ret2 ⊂ ret5), vs `vol10` ≈ 0.0, vs `low_turn60`/`mom_230_20`/`log_float_mv`/`rolling_beta60` ≈ 0. Yet after cross-sectional OLS residualization against the full control set (low_turn60, vol10, ret5, size, industry), residual IC = **−0.0192 (t = −12.0)** — the orthogonal component is itself significantly opposite-sign. The signal is not just redundant ret5; it adds negative-alpha information.
3. **Stability — consistently opposite, not unstable.** Sub-period ICs: 2010–2016 −0.0566 (t=−12.4), 2017–2021 −0.0122 (t=−2.3), 2022–2025 −0.0134 (t=−1.8). Annual IC negative in **15/16 years** (only 2023 +0.0099). Causal vol regimes: high-vol −0.0364, low-vol −0.0283 — negative in both.
4. **Turnover destruction — CONFIRMED.** TS-CSNet V2 biweekly Top-50 backtest 2017–2025, direction +1 (bt-001-f06c2613): Ann_Excess **−9.97% at 0x fees, −15.36% at 1x, −20.39% at 2x**; IR −1.53 (1x); one-way turnover 21.3x/yr; ExPost_Beta 1.00; negative excess in 8/9 years (only 2023 +7.1%). Even costless, the +1 trade loses ~10%/yr — the failure is sign-first, cost-second.

## Conclusion
The +1 price-volume-momentum hypothesis is decisively falsified on TS-CSNet V2 / CSI500 2010–2025: statistically significant opposite-sign RankIC, robust across periods and regimes, surviving full controls with negative sign, and economically destructive under realistic turnover. Per pre-registration, research stopped honestly at `opposes` without flipping direction or iterating rescue variants.

## Limitations
- Single base specification evaluated (no winsorization variants); justified because the primary opposite-sign falsification threshold was met on the exact pre-registered formula.
- Backtest covers the exposed 2017–2025 panel; does not model market impact or delisting recovery (per receipt caveat).
- KB was empty; no prior QuantEvo findings could be cross-checked.
- The residual negative IC suggests the underlying 2-day reversal effect is real and persistent; a future (separately pre-registered) study could test direction −1 or reversal-residual designs — deliberately not done here to avoid post-hoc direction flipping.
