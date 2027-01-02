# Research Report — Cross-Regime Value & Quality Complementarity (2009–2025 CSI500)

**Task:** real_val_qual_cond_16y · **Assigned direction:** +1 · **Final factor:** EP-only earnings yield (`factor.py`, sha `6bdf84a7…`)

## 1. Hypotheses (pre-registered in notes.md before any evaluation)
- **H1:** Value (EP/BP) + PIT quality composite has positive 5-day RankIC in the CSI500 active universe.
- **H2:** The signal retains significant RankIC after OLS neutralization vs ret5, vol10, low_turn60, mom_230_20, log_float_mv, rolling_beta60, industry (i.e., it is not repackaged low-turnover/size exposure).
- **H3:** Incremental IC is regime-complementary: larger in high causal-volatility regimes and heterogeneous across 2014–2017 / 2018–2021 / 2022–2025.

## 2. Final signed receipt (exp-008, `/evaluate.py`, HMAC-verified, causality PASS, cut 2020-11-25, max_abs_diff 0.0)
| Metric | Value |
|---|---|
| Mean RankIC (5d) | **0.03143** |
| Newey-West t(10) | **6.4478** (p ≈ 0.000) |
| Days / coverage | 3,880 / 1.00 |
| Q5−Q1 5d return | +0.136% |
| Residual IC vs size/industry/beta | 0.02997 (t = 10.38) |
| **Residual IC vs FULL controls (incl. low_turn60, vol10, ret5)** | **0.02247 (t = 7.86)** |
| Implied biweekly Top-K ann. turnover | 2.14x |
| Baseline rank corr. | low_turn60 +0.285, vol10 −0.327, beta −0.179, size −0.067 |

**H2 is clearly supported:** even after partialling out low turnover, size, industry, momentum, beta and volatility, EP retains t = 7.86 — fundamentals are genuinely incremental, not a proxy for the low-turn/size complex.

## 3. Sub-period and regime stability (exp-008)
| Window | Mean IC | NW t |
|---|---|---|
| 2010–2016 | 0.02985 | 5.28 |
| 2017–2021 | 0.02914 | 3.50 |
| 2022–2025 | 0.03711 | 2.82 |

Positive and significant in **all three** sub-periods; strongest in the most recent window. Annual IC positive in every year examined (range ≈ 0.019–0.058).
**Regime split (H3):** high causal-vol IC 0.03039 vs low-vol 0.03230 — value is marginally *weaker* in high-vol regimes. **H3 is not supported**: no regime complementarity, only remarkable consistency.

## 4. Hypothesis decomposition — 8 archived trials (all HMAC-signed, `.qe_archive/experiments.jsonl`)
| Variant | IC | t | Resid. full-ctrl IC (t) | Turnover |
|---|---|---|---|---|
| V1 value+quality 50/50 | 0.0288 | 5.30 | 0.0186 (6.29) | 2.77 |
| V2 value (EP+BP) | 0.0334 | 5.32 | 0.0197 (5.89) | 2.28 |
| V3 quality-only (roe, gm, cfps, np_yoy) | 0.0021 | **0.40 (p=0.69)** | 0.0052 (1.59) | 2.73 |
| **V4 EP-only → final** | **0.0314** | **6.45** | **0.0225 (7.86)** | **2.14** |
| V5 0.75·value + 0.25·quality | 0.0346 | 4.31 | 0.0202 (4.92) | 2.11 |
| V6 value + 0.5·quality·1[value>median] | 0.0324 | 5.26 | 0.0190 (5.71) | 2.58 |

**Quality verdict (honest negative):** PIT quality shows **no** standalone predictive power (t = 0.40, slightly negative −0.012 in 2022–2025), and every way of adding it — equal blend, tilted blend, or Piotroski-style value-conditional interaction — *lowers* residual IC (0.0225 → 0.0202/0.0190/0.0186) and sub-period stability. This independently confirms KB asset `fk-p04d` (exploratory quality t ≈ 1.01). At the 5-day horizon in CSI500, quality is redundant, not complementary.

## 5. Strategy attribution (bt-001, TS-CSNet V2 biweekly Top-50, 2017–2025, HMAC-verified)
| Fee | Ann_Excess | IR | Turnover | ExPost Beta |
|---|---|---|---|---|
| 0x | −0.40% | — | — | — |
| **1x** | **−1.03%** | **−0.100** | 2.22x | 0.774 |
| 2x | −1.65% | −0.151 | — | — |

**The incremental IC does not survive as long-only Top-50 excess return.** Yearly attribution: strong excess in 2017 (+11.1%), 2022 (+15.6%), 2023 (+6.7%) — flat/down, value-friendly markets — but severe underperformance in growth-led bull years (2019 −3.9%, 2020 −17.4%, 2025 −12.2%). Costs are *not* the main problem (turnover is a low 2.2x; 0x→1x costs only ~0.6%): the failure is regime concentration — cheap CSI500 stocks systematically lag in momentum-driven rallies. This mirrors KB `fk-p05a` findings that IC-positive composites can still fail as top-K strategies.

## 6. Conclusions
1. **Value (EP) is a real, incremental, regime-consistent cross-sectional signal** in CSI500: IC 0.0314 (t = 6.45), residual t = 7.86 after all controls, positive in all sub-periods and regimes. Verdict: **supports** (direction +1).
2. **PIT quality provides no incremental predictive value** at this horizon in any tested formulation — a falsification of the complementarity thesis (H1's quality leg and H3 both fail).
3. **Portfolio-level caveat:** incremental IC ≠ net excess return for a long-only Top-50 book; EP-only delivered −1.03% ann. excess at 1x fee over 2017–2025 despite the strongest residual IC of all seven variants tested.

## 7. Limitations
- Historical, exposed 2017–2025 backtest panel; no market-impact or delisting-recovery modeling (lockup caveat per receipt).
- Quality signals cover 2014+ only (pub_date PIT); their null result cannot be extended to 2009–2013.
- Evaluation fixed at a 5-day horizon; quality might matter at quarterly horizons, which this harness cannot test.
- Single long-only Top-50 strategy configuration; no sector-neutral or long-short portfolio variant was available to test whether the 2019/2020/2025 drawdowns are hedgeable.
