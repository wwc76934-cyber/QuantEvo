# Research Notes — real_turnover_falsify_16y (Direction: +1)

## Context from KB (queried before any evaluation)
- `fk-p05a-liquidity-instability-decay` (verified_historical_falsification): a liquidity-instability
  combo had raw RankIC -0.0419 but controlled IC only -0.01396, decaying to -0.00256 (t=-0.69) in
  2022-2025; TS-CSNet V2 biweekly Top50 gave -8.81% ann excess at 1x fee with 17.11x one-way turnover.
  Suggested next step: longer-horizon turnover stability (40-60d) instead of 10-20d amount spikes.
- `fk-p04d-simple-vs-ridge-baseline`: low-turnover simple benchmarks beat a 9.14x-turnover rolling
  ridge; prefer turnover-aware smoothing / low-turnover shrinkage.

## Pre-registered hypotheses (written BEFORE first /evaluate.py run)
- **H1 (primary rescue)**: A slow, turnover-aware blend of classic direction-1 anomalies —
  short-horizon reversal (buy 5d losers), low volatility (-vol10), low turnover (-turn60) —
  with the fast reversal leg smoothed by a 5-day trailing mean of its cross-sectional rank,
  keeps positive RankIC while cutting implied turnover enough to survive fees.
  Success gate: direction*mean RankIC >= 0.01, p <= 0.05, implied turnover materially below
  the 17x of the falsified factor, and positive 2017-2025 gross excess in backtest.
- **H2 (vol-conditional gating)**: Gating the fast reversal leg to low-market-vol regimes
  (trailing 252d median of a causal market-vol proxy) improves sub-period stability and
  net-of-fee results vs H1, because reversal crashes in high-vol regimes.
- **H3 (turnover-penalized blending)**: If H1/H2 still imply > ~10x turnover, shift weight from
  the fast reversal leg to the persistent low-vol/low-turn legs (or lengthen smoothing to 10d)
  to trade IC for turnover; accept only if net excess at 1x fee improves.
- **Falsification path**: If no variant achieves direction*mean >= 0.01 with p <= 0.05 AND
  non-negative 1x-fee backtest excess, record a rigorous falsification: quantify the
  IC-vs-turnover frontier (gross edge per unit turnover vs fee drag) and why smoothing/gating
  cannot rescue short-horizon alpha (IC decay post-2021 + residual turnover floor).

## Decision rule (pre-registered)
- Evaluate H1 first. If controlled/incremental IC >= 0.01 and turnover < 10x → backtest it.
- Else try H2 gating, then H3 re-weighting. Max ~4-5 evaluate iterations, then final backtest(s)
  on the best variant; reserve final calls for deliverable verification.

## Experimental log

### Exp 1 — V1 blend (rev5 5d-smoothed 0.5 / lowvol 0.3 / lowturn 0.2, composite 3d smooth)
Receipt exp-001-37cd4d02: mean RankIC **0.0428**, NW t **9.02**, p≈0, days 3880, causality passed.
Sub-periods all positive: 2010-16 0.0484 / 2017-21 0.0335 / 2022-25 0.0448.
Controlled: resid size+ind+beta IC 0.0418 (t=13.4) — robust to size/industry/beta.
**Problems:** (1) implied biweekly TopK turnover **19.86x** — worse than the falsified 17.11x;
(2) resid full-control (lowturn+vol+ret5+size+ind) IC **-0.00009** → zero incremental value beyond
the lowturn/vol/ret5 baselines; baseline corrs vol10 -0.58, low_turn60 0.51, ret5 -0.35;
(3) biweekly rank autocorr only 0.287 → the fast reversal leg dominates rank churn.
**Decision:** raw IC is strong but the signal as blended is a high-churn repackaging of baselines.
Per H3, strip/lengthen the fast leg and lean on persistent legs to cut turnover toward the
net-positive zone, then test strategy-level viability. V2 = lowvol + lowturn only, 5d smooth.

### Exp 2 — V2 persistent legs only (lowvol 0.5 / lowturn 0.5, composite 5d smooth)
Receipt exp-002-3fcd625a: mean RankIC **0.0463**, NW t **7.61**, p≈0; turnover **8.53x** (down from
19.86x); biweekly autocorr 0.892. Sub-periods: 0.0414 / 0.0452 / 0.0563 — stable, even 2022-25 best.
Full-control residual IC 0.00269 (t=1.63) — small positive, not significant; corr with low_turn60
baseline 0.93 → mostly a repackaged low-turnover/low-vol signal.
Backtest bt-001 (2017-25 biweekly Top50): 0x **+2.34%**, 1x **+0.16%** (IR -0.06), 2x -1.96%,
turnover 7.49x. Roughly breakeven net of 1x fees; strong years 2018/21/22/23/24, weak 2017/19/20/25.
**Decision:** direction is right but net edge is thin. Per H3, cut turnover further (longer windows:
vol20, turn120) and add a persistent long-term-reversal leg (-mom_230_20) to lift gross excess.
Target: 1x-fee ann excess clearly positive (>1%). V3 = 0.35*(-vol20) + 0.35*(-turn120) +
0.30*(-mom230_20), composite 10d smooth.

### Exp 3 — V3 longer windows + long-term reversal leg
Receipt exp-003-3e55c45e: mean RankIC **0.0265**, NW t **4.44**, p=1e-5; turnover **5.52x**;
biweekly autocorr 0.959. Sub-periods: 0.0314 / 0.0164 (t=1.58, weak) / 0.0308.
**Key finding:** full-control residual IC **-0.01183 (t=-3.78)** — significantly negative. The
long-term-reversal leg (-mom230_20, corr -0.62 with mom_230_20 baseline) subtracts value once
lowturn/vol/ret5/size/ind are controlled. 2017/2020/2025 annual IC negative.
**Decision:** ltrev leg hurts; longer windows cost too much IC (mid-period t only 1.58). Revert to
V2's components (vol10/turn60) but lengthen composite smoothing 5d→10d to cut turnover, and test a
mild liquidity-stability leg (low 60d variance of daily amount, the KB-suggested 40-60d horizon) as
### Exp 5 — V5 = V2 components with 10d composite smoothing
Receipt exp-005-09a06c38: mean RankIC **0.0445**, t **7.29**; implied turnover **7.50x**; sub-periods
0.0397 / 0.0438 / 0.0538 (stable); full-control residual IC +0.0037 (t=1.88, n.s.).
Backtest bt-003: 0x +2.05%，1x **+0.18%** (IR -0.06)，2x -1.65%，actual turnover **6.43x**.
**Conclusion of the turnover sweep:** smoothing cut turnover 19.86x → 6.43x (3.1x reduction) and
lifted net result from deeply negative to ~breakeven, but gross excess plateaus at ~2.0-2.3%/yr while
fee drag ≈ 0.29% per unit turnover (confirmed across bt-001/002/003) → net ceiling ≈ +0.2%/yr.
**Final direction of the study:** rigorous falsification-with-partial-rescue. The short-horizon
reversal/liquidity signal itself cannot survive: (a) it adds churn without adding blend IC;
(b) zero incremental value vs lowturn/vol/ret5/size/ind baselines; (c) the turnover floor of a
biweekly Top50 book (~6.4x even with maximally persistent signals) times fee ≈ 1.9%/yr exceeds the
available gross edge. Final deliverable = V5 (best net result, stable sub-periods, causality clean).

### Exp 4 — V4 persistent blend + liquidity-stability leg (10d smooth)
Receipt exp-004-d5b5913c: mean RankIC **0.0422**, t **7.70**; turnover **9.32x** (10d smoothing did not
offset the extra leg's churn); sub-periods 0.0316 / 0.0474 / 0.0542; full-control residual IC
**+0.00615 (t=3.41)** — 首个显著为正的增量价值，说明60d金额稳定度腿在基线之外有真实信息。
Backtest bt-002: 0x +2.05%, 1x **-0.42%**, 2x -2.82%, turnover 8.52x — strategy-level worse than V2
(2022/2025 yearly excess clearly worse).
**Fee math:** backtests imply fees ≈ 0.29% per unit turnover (V2: 2.18%/7.49x; V4: 2.47%/8.52x).
**Decision:** the amt_stab leg adds incremental IC but hurts the Top50 strategy. Revert to V2
components, only lengthen composite smoothing 5d→10d (V5) to push turnover from 8.5x toward ~6x
while keeping IC ~0.045, aiming to turn 1x-fee net positive.
