# Research Report: Turnover Acceleration in CSI500 (sel_turn_accel_falsify_16y)

## Hypothesis (assigned direction +1)
Short-term turnover acceleration — `acc = turn.rolling(5).mean() / turn.rolling(20).mean()`, strictly causal, masked to `in_csi500 == 1 & tradable == 1` — predicts **higher** 5-day forward open-to-open returns (rising turnover → attention → continuation).

## Verdict: **OPPOSES** (significant opposite-sign evidence; hypothesis falsified)

## Primary receipt evidence (exp-001-88be0f48, factor v1 = ma5/ma20, causality passed)
| Metric | Value |
|---|---|
| Days / coverage | 3880 / 0.939 |
| Mean RankIC | **-0.01474** (direction×mean = -0.01474 ≤ -0.01) |
| Newey-West t(10) | **-4.35**, p = 1e-5 |
| Sub-period IC | 2010-16: -0.0161 (t=-3.22) · 2017-21: -0.0145 (t=-2.42) · 2022-25: -0.0127 (t=-1.78) |
| Annual IC | negative in 13/16 years |
| Causal regimes | high-vol -0.0225 · low-vol -0.0083 |
| Implied biweekly Top-K turnover | 23.03x/yr |

Rising turnover relative to its own 20-day baseline predicts **lower** returns — the classic over-attention/lottery-demand effect, the exact opposite of the assigned hypothesis. The sign is consistent across all three sub-periods (no post-2021 sign flip, though magnitude eases).

## Opposite-sign robustness (exp-003-5920314f, variant turn5/turn60)
- Mean RankIC **-0.02996** (t=-7.42), negative in **all 16 years**; sub-periods -0.0337 / -0.0266 / -0.0278.
- Full-control residual IC (vs low_turn60, vol10, ret5, size, industry): **-0.01244 (t=-5.07)** — the opposite-sign effect survives full controls with the slower baseline. The falsification is not a 5/20-window artifact.

## Confounding check (honest limitation)
For the assigned 5/20 factor: correlations with baselines are ret5 +0.33, vol10 +0.19, low_turn60 +0.08. After size/industry/beta residualization the IC stays -0.0168 (t=-7.26), but after the **full** control set the residual shrinks to -0.0032 (t=-1.62) — not significant. So for 5/20 specifically, much of the raw opposite-sign signal overlaps known reversal/volatility/low-turnover effects; the independent acceleration component is weak (though the 5/60 variant's residual is clearly significant). The `opposes` verdict rests on the significant raw opposite-sign IC per the verdict contract, with this caveat recorded.

## Strategy & turnover attribution (bt-001-88be0f48, TS-CSNet V2 biweekly Top-50, 2017-2025, direction +1)
| Fee | Ann_Excess | IR |
|---|---|---|
| 0x | **-6.07%** | — |
| 1x | **-11.66%** | -1.34 |
| 2x | **-16.74%** | -1.98 |

Ann_OneWay_Turnover 21.2x; negative excess in 8/9 years (only 2021 positive, +7.7%); ExPost_Beta ≈ 0.94. Each 1x fee step costs ~5.1-5.6%/yr. Even the reverse direction would net only ≈ +0.5% at 1x and turn negative at 2x — **the signal is not tradable in either direction after realistic fees**, matching KB prior fk-p05a (liquidity-instability factor: 17.1x turnover, -8.8% net at 1x).

## Conclusion
The assigned hypothesis is falsified: turnover acceleration carries significant **negative** predictive sign for 5-day returns in CSI500 (raw IC -0.0147, t=-4.35; robust across windows and sub-periods), and trading it in the assigned direction loses 6-17% annual excess depending on fees. No direction flip was performed; the honest outcome is `opposes`, with the caveat that the 5/20 variant's incremental value over standard controls is not significant while the 5/60 variant's is.

## Limitations
- Historical exposed 2009-2025 CSI500 panel; not an out-of-sample blind test.
- Backtest does not model market impact or delisting recovery; biweekly Top-50 engine only.
- Fundamentals unused; acceleration measured on daily `turn` only (intraday/intraday-volume mechanisms untested).
