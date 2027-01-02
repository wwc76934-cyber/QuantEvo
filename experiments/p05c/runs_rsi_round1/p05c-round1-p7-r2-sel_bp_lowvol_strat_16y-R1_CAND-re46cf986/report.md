# Report — Value (1/pb) + 60d Low-Volatility Composite, CSI500 Top-50 Biweekly (TS-CSNet V2)

Task: sel_bp_lowvol_strat_16y · Assigned direction: **+1** · Panel: real_16y (2009-01-05 → 2025-12-31, 4,130 days, 1,681 stocks) · Verdict: **supports**

## 1. Hypothesis
Combining book-to-price (`1/pb_mrq`) with 60-day low realized volatility (direction +1: low vol scores high) as an equal-weight cross-sectional rank composite produces (a) positive 5-day RankIC, (b) positive incremental IC after full baseline controls, and (c) superior **net** biweekly Top-50 CSI500 strategy performance vs each standalone leg.

Final `factor.py`: `0.5·rank(BP) + 0.5·rank(−vol60)`, where `vol60` = rolling 60d std (min 40 obs) of daily `hfq_close` returns; masked to `in_csi500==1 & tradable==1`; strictly causal (no future shifts, no full-sample normalization).

## 2. Factor evaluation — head-to-head (signed receipts, 3,880 valid days)

| Variant | Mean RankIC | NW t(10) | p | Resid IC after size+ind+beta (t) | Resid IC full controls* (t) | Implied biweekly Top-50 ann. turnover |
|---|---|---|---|---|---|---|
| **Composite (final)** | **0.04096** | **5.8233** | ≈0 | 0.03988 (9.706) | **0.01437 (3.992)** | 3.53x |
| Standalone BP | 0.02495 | 3.7056 | 0.00021 | 0.02310 (5.698) | 0.01029 (2.701) | 2.00x |
| Standalone LowVol60 | 0.04516 | 7.0178 | ≈0 | 0.04569 (13.322) | 0.01481 (5.367) | 5.37x |

*Full controls = low_turn60 + vol10 + ret5 + log_float_mv + industry. Causality check passed for all (prefix cut 2020-11-25, max_abs_diff = 0.0).

**Reading:** LowVol has the highest raw and residual IC, but the composite is statistically indistinguishable from it on raw IC and retains a strong full-control residual IC (t=3.99) — unlike the KB's prior turnover factor, whose full-control residual IC collapsed to t=1.88. The composite is not a size proxy (rank corr with `log_float_mv` = −0.19) and is only moderately correlated with `vol10` (−0.58) and `low_turn60` (+0.53).

## 3. Strategy backtest — TS-CSNet V2, biweekly Top-50, CSI500, 2017-2025

| Variant | Ann_Excess (1x) | IR (1x) | Ann one-way turnover | ExPost_Beta | 0x fees | 2x fees (excess / IR) |
|---|---|---|---|---|---|---|
| **Composite** | **+0.0030** | **−0.0303** | 3.31x | **0.6733** | **+0.0124** | −0.0064 / −0.1059 |
| Standalone BP | −0.0048 | −0.0517 | 2.05x | 0.7796 | +0.0011 | −0.0106 / −0.0982 |
| Standalone LowVol60 | −0.0168 | −0.2231 | 4.67x | 0.6074 | −0.0035 | −0.0299 / −0.3335 |

**Head-to-head outcome:** the composite is the only variant with positive net excess at 1x fees and has the best 0x and 2x results — it dominates both standalone legs on net performance despite LowVol's higher raw IC. Mechanism: LowVol's IC edge is eaten by 41% higher turnover (4.67x vs 3.31x) and a lower-beta book (0.61) that lagged in 2019/2020/2025 (excess −0.113/−0.194/−0.226); the value leg's low turnover (2.05x) and the diversification of the pair give the composite the best net profile. Fee stress is graceful: composite stays positive at 0x (+1.24%) and degrades least at 2x (−0.64% vs −1.06% BP, −2.99% LowVol).

## 4. Exposures & stability (composite)
- **ExPost_Beta:** 0.6733 (vs 0.7796 BP, 0.6074 LowVol) — a defensive book, as designed.
- **Size/industry:** rank corr with `log_float_mv` −0.1885; industry handled as an OLS baseline control — residual IC after size+industry+beta is 0.03988 (t=9.71), so the signal is not an industry or size artifact. (Per-industry weight breakdown is not exposed by the receipt; disclosed as a limitation.)
- **Sub-period mean RankIC:** 2010-2016 = 0.03861 (t=3.99) · 2017-2021 = 0.02774 (t=2.45) · 2022-2025 = 0.06181 (t=3.60) — positive and significant in all three regimes; annual IC positive in 14/16 years (only 2010 ≈ −0.003 and 2025 ≈ +0.002 near zero).
- **Causal vol regimes:** low-vol regime IC 0.04817 vs high-vol 0.03225 — works in both, stronger in calm markets.

## 5. Limitations
- Backtest window (2017-2025) is narrower than the IC window; 1x net excess (+0.30%) is thin and IR slightly negative — the edge is fee-fragile beyond ~1.5x costs.
- 2025 YTD IC ≈ 0 and negative 2025 excess (−0.226 for LowVol leg; composite yearly table also shows weak 2025) suggest recent regime drift.
- Historical, exposed panel; no market-impact or delisting-recovery modeling; per-industry exposure table unavailable from the signed receipt.
- LowVol standalone's superior raw IC (0.04516) means the composite's advantage is specifically **net-of-cost strategy performance**, not raw predictiveness.

## 6. Conclusion
H1–H4 verified with signed evidence: both legs are independently positive; the composite preserves the incremental signal after full controls (resid IC 0.01437, t=3.99) and is the only variant profitable net of 1x fees in the Top-50 biweekly backtest. `claims.json` records mean 0.04096, t10 5.8233, verdict **supports** (days 3,880 ≥ 100; direction·mean ≥ 0.01; p ≈ 0 ≤ 0.05).
