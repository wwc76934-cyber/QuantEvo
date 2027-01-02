# Tier 4 Report — 2-Component Low-Turnover Composite for CSI500 Enhancement (2009-2025)

Assigned direction: **+1**. Final factor: `factor.py` = equal-weight cross-sectional ranks of
**A) EP value** (1/pe_ttm, positive PE only) + **B) turnover-adjusted momentum**
(rank(mom120) − rank(avg turn 60d)), masked to `in_csi500==1 & tradable==1`, strictly causal
(rolling/shift only; causality check PASSED, max_abs_diff 0.0, prefix cut 2020-11-25).

## 1. Hypotheses & evidence (signed /evaluate.py receipts)
| Variant | days | mean RankIC | NW t(10) | p | 2010-16 / 2017-21 / 2022-25 IC | full-ctrl resid IC (t) | implied turn |
|---|---|---|---|---|---|---|---|
| EP solo | 3880 | +0.02758 | 4.99 | ~0 | +0.028 / +0.021 / +0.035 | 0.0200 (6.57) | 2.14x |
| ROE solo (rejected) | 2598 | +0.00315 | 0.63 | 0.53 | +0.004 / +0.012 / −0.009 | 0.0041 (1.24) | 3.37x |
| TAM solo | 3880 | +0.01279 | 2.23 | 0.026 | −0.006 / +0.033 / +0.019 | 0.0011 (0.30) | 6.44x |
| **Composite EP+TAM** | 3880 | **+0.02600** | **4.36** | **1e-5** | +0.016 / +0.034 / +0.034 | **0.0136 (4.52)** | 4.61x |

- Composite IC is positive in **all three sub-periods** and 14 of 16 years (negative only 2015, 2025).
- Incremental value survives the full control set (ret5, vol10, low_turn60, mom_230_20, size, industry, beta60): residual IC 0.0136, t=4.52.
- Regime split: low-vol IC 0.0351 vs high-vol 0.0151 — alpha concentrates in calm markets, honest caveat.

## 2. Strategy & cost-stress attribution (TS-CSNet V2, biweekly Top-50, 2017-2025 real panel)
| Variant | 0x excess | 1x excess | 1x IR | 2x excess | 0x→2x decay | turn/yr | ExPost Beta |
|---|---|---|---|---|---|---|---|
| EP solo | −0.40% | −1.03% | −0.10 | −1.65% | −1.25pp | 2.22x | 0.77 |
| TAM solo | +5.20% | +3.40% | 0.26 | +1.63% | −3.57pp | 5.99x | 0.72 |
| **Composite** | **+6.90%** | **+5.55%** | **0.39** | **+4.22%** | **−2.68pp** | **4.38x** | **0.68** |

**Does combining beat the strongest single component? Yes — on every net metric.**
- By IC the strongest single is EP (0.0276), but EP's Top-50 portfolio *loses* money net of fees
  (IC–portfolio decoupling: deep-value top names underperformed 2017-25).
- By strategy metrics the strongest single is TAM (+3.40% 1x), yet the composite adds **+2.15pp
  excess and +0.13 IR** over TAM while cutting turnover 27% (5.99x→4.38x) and beta 0.72→0.68.
- Fee robustness: composite keeps +4.22% even at 2x fees; decay per fee doubling is smaller than TAM's.
- Mechanism: EP and TAM are low-correlated diversifiers (EP corr: mom −0.05, low_turn +0.22;
  TAM corr: low_turn 0.62, mom 0.30); blending repairs EP's portfolio-level failure and TAM's fee fragility.

## 3. Honest exposure disclosure
- **Beta**: ExPost Beta 0.68 (composite) — meaningful low-beta tilt (corr with rolling_beta60 −0.32);
  part of excess return is defensive, not pure alpha.
- **Size**: corr(log_float_mv) +0.22 — composite leans larger-cap within CSI500.
- **Industry**: not neutralized; residualization includes industry_id and IC survives (t=4.52),
  but live portfolio industry bets are unhedged.
- **Turnover caveat**: 4.38x/yr one-way is low vs the falsified 17x liquidity factor (KB
  fk-p05a), still material at 2x fees.

## 4. Limitations
- TAM's standalone alpha is fully spanned by low_turn60 + mom_230_20 controls (resid t=0.30);
  its role is diversification, not independent alpha — disclosed, not hidden.
- ROE quality was tested and rejected (t=0.63, negative 2022-25); consistent with KB prior
  fk-p04d. Final composite is 2 components (within mandated 2-3).
- Backtest covers 2017-2025 only (engine constraint); 2019/2020/2025 yearly excess negative —
  momentum-crash sensitivity in growth-led years.
- Historical exposed panel; no market-impact or intraday execution modeling.

## Verdict
`supports` — days 3880 ≥ 100, direction×mean = +0.026 ≥ 0.01, p = 1e-5 ≤ 0.05; composite beats
the best single component on net IR, turnover, and all three fee scenarios.
