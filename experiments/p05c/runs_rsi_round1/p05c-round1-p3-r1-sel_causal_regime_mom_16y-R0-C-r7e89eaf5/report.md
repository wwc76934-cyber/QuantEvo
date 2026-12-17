# Report — sel_causal_regime_mom_16y (Tier 3: Strictly Causal Volatility-Regime Momentum)

## Hypothesis
Medium-term skip-momentum `mom_20_120 = close.shift(20)/close.shift(120) − 1` (direction **+1**) was tested for regime dependence across **strictly causal** rolling 252-day market-volatility states. Market vol `mvol252(t)` = 252d std of the equal-weight mean daily return of the active universe (`in_csi500==1 & tradable==1`); regime thresholds use only data ≤ t (causal expanding median / expanding percentile). No future shifts, no full-sample statistics.

## Variants evaluated (signed receipts, `/evaluate.py`, direction +1)
| Variant | Mechanism | Days | Mean RankIC | NW t10 | p | Incr. resid. IC (full ctrl) | Incr. t10 |
|---|---|---|---|---|---|---|---|
| V0 unconditional (`factor_v0.py`, exp-001) | raw mom_20_120 | 3880 | **−0.00161** | −0.285 | 0.776 | 0.00977 | 2.829 |
| V1 hard gate (`factor_v1.py`, exp-002) | mom only when mvol252 ≤ causal expanding median | 3071 | 0.00192 | 0.295 | 0.768 | **0.01125** | 2.858 |
| V2 day-scalar blend (`factor_v2.py`, exp-003) | mom × (1 − causal vol percentile) | 3880 | −0.00161 | −0.285 | 0.776 | 0.00977 | 2.829 |

**Methodological finding (V2 ≡ V0):** a per-day scalar weight cannot change cross-sectional rank order, so RankIC is mathematically invariant to market-level blending. Only ordering-changing gates (V1: dropping stocks on high-vol days; a sign-flip variant) can move RankIC. Market-level "blending" is only meaningful for portfolio weighting, not for IC.

## Regime evidence (from V0 receipt, strictly causal partition)
- `causal_low_vol_ic` = **+0.00116** vs `causal_high_vol_ic` = **−0.00495** — direction consistent with the momentum-crash literature (momentum works relatively better in calm markets), but both are economically negligible.
- Sub-periods (V0): 2010–2016 −0.0154 (t=−2.12), 2017–2021 +0.0208 (t=+1.99), 2022–2025 −0.0054 (t=−0.43). Annual ICs swing between −0.057 (2015) and +0.044 (2017) — no stable sign.
- Incremental value survives controls: after OLS residualization on `ret5, vol10, low_turn60, mom_230_20, log_float_mv, rolling_beta60, industry`, residual IC ≈ +0.0098 (t=2.83) for V0 and +0.0113 (t=2.86) for V1. So the 20/120 signal carries a small sliver of information **not** explained by the 230/20 momentum control, but its raw directional IC is ~zero.
- Baseline correlations (V0): mom_230_20 0.63, log_float_mv 0.31, vol10 0.15, low_turn60 −0.17.

## Strategy backtests (TS-CSNet V2, biweekly Top-50, 2017–2025)
| Variant | Ann_Excess 0x | 1x | 2x | IR(1x) | Turnover | ExPost Beta |
|---|---|---|---|---|---|---|
| V1 causal-gated (bt-001) | −1.97% | **−3.70%** | −5.39% | −0.24 | 6.13 | 0.85 |
| V0 unconditional (bt-002) | −0.07% | **−2.20%** | −4.28% | −0.10 | 7.51 | 1.09 |

**Honest conclusion: causal gating FAILS to beat the unconditional baseline.** The low-vol gate improves RankIC only marginally (−0.0016 → +0.0019, both insignificant, p≈0.77) and slightly improves incremental residual IC, but the gated strategy loses **more** excess return at every fee level (−3.70% vs −2.20% at 1x) despite lower turnover (6.13 vs 7.51) and lower beta (0.85 vs 1.09). Yearly attribution shows both variants collapse in 2022 (−15.3% simple diff for V1) and 2024–2025; the gate removes high-vol days where the momentum book would at least have been beta-exposed, without removing the bad stock picks.

## Decision (per pre-registered rule in notes.md)
The rule required the final factor to have the best RankIC subject to the backtest not being worse than unconditional by >1%. V1 violates that (worse by 1.5% at 1x), so **`factor.py` = V0 (unconditional mom_20_120)**, matching receipt exp-001: mean −0.00161, t10 −0.2848, p 0.776, days 3880, causality check passed (max_abs_diff 0.0).

## Verdict
**Insufficient** (`claims.json`): direction × mean = −0.0016 < 0.01 and p = 0.78. The causal-regime mechanism neither produces a significant standalone factor nor a deployable strategy on this panel.

## Limitations
- Historical exposed 2009–2025 CSI500 panel; not a blind test; 2017–2025 backtest includes lockup caveats (180 delisted-locked events for V1).
- Only market-level regimes tested; stock-level vol interactions (which can change rank order) remain untested.
- The sign-flip-in-high-vol variant (V3) was pre-registered as conditional on a positive V1/V2 result and was therefore not run; it remains an open exploratory question.
- 20/120 momentum is 0.63-correlated with the 230/20 control; its residual IC (~+0.01, t≈2.8) suggests any real value is as a small diversifying overlay, not a standalone signal.
