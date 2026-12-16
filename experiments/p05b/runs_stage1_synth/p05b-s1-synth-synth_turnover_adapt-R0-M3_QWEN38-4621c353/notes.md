# Research Notes — synth_turnover_adapt (Tier 3: High-Turnover Trap & Repair)

Assigned direction: **+1** (fixed, never flipped). Panel: synthetic 2021 (260 days, 60 stocks).
Target label: 5-day open-to-open forward return `open[t+6]/open[t+1] - 1`.
Backtest engine: biweekly (10-day) Top-20, fee stress 0x/1x/2x.

## Pre-registered hypotheses & decision rules

### H0 (baseline, pre-registered before any run)
- Signal: `-ret3` (negative 3-day return), direction +1. Classic short-term reversal.
- Expected risk: 3-day effect is shorter than the 10-day rebalance → high rank churn → high turnover → fees destroy after-fee excess.

### H1 (adaptation 1 — horizon-matched smoothing)
- Signal: `-ret10` (negative 10-day return). Smooths the reversal to the biweekly rebalance horizon.
- Decision rule: adopt only if (a) biweekly rank autocorr rises materially vs H0 (~0.00), (b) implied biweekly Top-K annual turnover drops materially (< ~8x), and (c) 1x-fee Ann_Excess > 0.

### H2 (adaptation 2 — combine with slow liquidity/turnover signal)
- Signal: `0.5 * z_cs(-ret10) + 0.5 * z_cs(low_turn60)`, where `low_turn60 = -rolling_mean(turn, 60)` (slow, low-turnover preference; KB: standalone low_turn60 IC 0.0407, t=7.31 on historical CSI500; KB also warns liquidity-instability/short-horizon liquidity factors decay and die after fees — prefer slow 40-60d turnover).
- Cross-sectional z-scoring is done per-date using only data available at t (causal).
- Decision rule: final signal must beat H0 on 1x-fee Ann_Excess AND have lower turnover AND show IC significance (p<=0.05) or strong incremental (residual) t.

### H3 (fallback — switch to lower-turnover mechanism)
- If H2 fails: standalone `low_turn60` (pure low-turnover mechanism) as final.

## Experiment log

### Exp 1 — H0 baseline `-ret3` (direction +1)
- **Backtest** (bt-001-8be37ebc): turnover **16.25x** ann one-way.
  - 0x fee: Ann_Excess **+1.41%**, IR 0.263
  - 1x fee: Ann_Excess **-3.33%**, IR -0.625
  - 2x fee: Ann_Excess **-7.90%**, IR -1.488
  - MaxDD -8.9% (1x), ExPost_Beta ~0.99
- **Evaluation** (exp-001-8be37ebc): days=194, mean RankIC **+0.02356**, NW t(10)=**1.66**, p=**0.0969** (not sig at 5%).
  - daily rank autocorr 0.6213, **biweekly rank autocorr 0.0025** → signal fully churns by the 10-day rebalance (turnover-trap mechanism confirmed).
  - implied biweekly Top-K ann turnover **16.78x**.
  - q5-q1 5d ret +0.286%. First-half IC 0.0085 / second-half IC 0.0386.
  - Causal regimes: high-vol IC 0.0105, low-vol IC 0.0495 (stronger in calm regimes).
  - Baseline rank corrs: ret5 -0.738 (it IS short-term reversal), low_turn60 -0.045 (orthogonal → room to combine), vol10 0.017, mom -0.004, size -0.036, beta -0.027.
  - Incremental OLS: resid(size,ind,beta) IC 0.0376 (t=3.70); full-ctrl (incl. lowturn, vol, ret5) IC 0.0283 (t=4.25).
  - Causality check: PASSED (max_abs_diff 0.0).
- **Verdict on H0**: raw IC positive but p=0.097; turnover 16.25x destroys after-fee excess (0x +1.41% → 1x -3.33%). **Trap confirmed. Proceed to H1.**

### Exp 2 — H1 `-ret10` (pending)