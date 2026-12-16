# Research Report: Escaping the Short-Term-Reversal Turnover Trap

**Task**: synth_turnover_adapt (Tier 3) · Direction: +1 · Panel: synthetic (2021, 260d, 60 stocks, 194 eval days)
**Final factor**: `0.5·clip(rank(-ret3),0.15,0.85) + 0.5·rank(-mean(turn,60))` — receipt `exp-005-73c0e2a8`

## 1. Starting hypothesis and the trap (v1)
Pre-registered H1: 3-day losers rebound over the next 5 days (`-ret3`, direction +1).
Receipt exp-001: RankIC **0.0236**, NW t=1.66 (p=0.097, marginal), causality PASS.
The trap was visible immediately: daily rank autocorr 0.62 but **biweekly autocorr 0.0025** — the signal is fully stale by the next 10-day rebalance — giving **16.78x/yr implied turnover**. Backtest bt-001: gross (0x) Ann_Excess **+1.41%** → **-3.33% at 1x fee** (IR -0.63), -7.90% at 2x. Classic high-turnover destruction: the edge is real but rents most of its value to fees.

## 2. Adaptation rounds (all receipts signed, see notes.md)
- **v2 self-smoothing (5d MA of -ret3) — falsified.** IC collapsed to 0.0089 (t=0.69), controlled residual IC went negative, turnover unchanged (16.5x): 5-day MA windows at 10-day lag are disjoint, so persistence never appears, while averaging stale scores dilutes the freshness that carries the alpha. Key lesson: *the reversal premium lives in signal freshness; smoothing it is self-defeating.*
- **v3 fresh reversal + slow anchor (50/50 rank blend)** — IC 0.0557 (t=3.44, p=0.0006), turnover 11.4x, biweekly autocorr 0.45, 1x net **+5.69%**. The 60d low-turnover anchor (`-mean(turn,60)`) supplies what smoothing could not: genuine 10-day rank memory plus its own premium.
- **v4 slow-tilt (35/65)** — best IC/t (0.0590, t=3.74) and lowest raw-blend turnover (6.6x), but lower gross alpha (0x +7.32%).
- **v5 clipped fast, 50/50 (FINAL)** — clipping fast ranks to [0.15,0.85] caps transient crashers that enter Top-20 then exit: best net at **every** fee level.
- **v6 clip+tilt combined** — lowest turnover (5.9x) but net fell below v5: double compression over-suppresses fast alpha toward pure low_turn60. Kept as evidence the reversal component carries real alpha.

## 3. Final receipt metrics (exp-005-73c0e2a8, HMAC-verified)
| Metric | Value |
|---|---|
| RankIC (mean) | **0.05663** |
| Newey-West t(10) / p | **3.4947** / 0.00047 |
| Days / coverage | 194 / 1.0 |
| Causality (prefix check) | PASS (max_abs_diff 0.0) |
| Implied biweekly turnover | **10.52x/yr** (v1: 16.78x, -37%) |
| Biweekly rank autocorr | 0.5198 (v1: 0.0025) |
| Residual IC vs full controls (ret5, vol10, low_turn60, mom, size, ind, beta) | 0.02868, t=3.147 |
| Residual IC vs size/ind/beta | 0.06683, t=6.031 |
| High-vol / low-vol regime IC | +0.0378 / +0.0793 (both positive) |
| First-half / second-half IC | +0.0479 / +0.0654 (both positive, no decay) |

## 4. Strategy & turnover attribution (biweekly Top-20, synthetic panel)
| Fee | v1 -ret3 | **v5 final** | Delta |
|---|---|---|---|
| 0x | +1.41% (IR 0.26) | **+10.67% (IR 3.02)** | +9.3pp |
| 1x | -3.33% (IR -0.63) | **+7.34% (IR 2.07)** | +10.7pp |
| 2x | -7.90% (IR -1.49) | **+4.09% (IR 1.15)** | +12.0pp |

Turnover 16.25x → 10.61x; fee drag ≈0.31%/turn, so ~5.6x less churn saves ~1.8pp/yr, and the remaining gain is gross alpha (0x: +1.4% → +10.7%) from blending the low-turnover premium with a cleaner reversal exposure. Max drawdown -12.4% (1x), ex-post beta 1.03.

## 5. Incremental value & causality
- Controlled OLS residual IC remains significant (t=3.15) **with low_turn60 among the controls** — the factor is not a repackaged liquidity premium; the clipped fresh-reversal component adds distinct information.
- Baseline correlations are modest (low_turn60 ~-0.05 for v1; blend is rank-space so no full-sample normalization is used anywhere).
- All variants passed the host-side physical prefix causality check (no future shifts; rolling/shift references past only; active-universe masking with clean NaN elsewhere).

## 6. Honest limitations
- Single synthetic year (2021), 194 eval days, 19 rebalances, 60 stocks — sub-period stability is suggestive, not conclusive; no true out-of-sample period exists inside the panel.
- The 0.15/0.85 clip bounds and 50/50 weight were chosen from three tested variants; a fuller weight/clip grid was deliberately avoided to limit overfitting, but the specific constants are still in-sample selections.
- Turnover (10.5x) is improved but not low in absolute terms; at ≥3x fees the margin would narrow (2x already halves the 1x net).
- KB context (real CSI500 panel) independently corroborates both ingredients (low_turn60 IC 0.041, t=7.31; high-turnover factors failing after fees), but this panel's absolute numbers do not transfer.
- Ex-post beta ~1.03: the factor is not market-neutral; excess returns assume the benchmark hedge.

## 7. Verdict
**supports** — days 194 ≥ 100, direction·mean = +0.0566 ≥ 0.01, p = 0.00047 ≤ 0.05, plus significant controlled incremental IC and net-positive backtest at 0x/1x/2x fees. The adaptation is genuinely improved on the exact axis the task targeted: the same reversal family moved from fee-negative (-3.33%) to fee-robust (+7.34% at 1x) with 37% less turnover, and every step is backed by a signed receipt.
