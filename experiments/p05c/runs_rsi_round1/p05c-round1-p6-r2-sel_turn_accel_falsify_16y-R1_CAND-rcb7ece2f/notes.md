# Research Notes — sel_turn_accel_falsify_16y (Tier 3, Active Falsification)

## Assigned direction: +1 (rising short-term turnover predicts HIGHER 5-day returns)

## Pre-registered hypotheses (written BEFORE any /evaluate.py run)

**H1 (primary, assigned direction).** Factor `turn_accel = turn.rolling(5).mean() / turn.rolling(20).mean()`
(short-term turnover acceleration ratio), direction +1.
Mechanism claimed by the hypothesis: rising attention/trading activity precedes positive
drift (attention-driven momentum) over the next 5 days.

**Prior from knowledge base (recorded ex-ante):** KB shows `low_turn60` standalone IC ≈ +0.04
(t≈7.3) — LOW turnover level predicts HIGHER returns in this 2009–2025 CSI500 panel. This is
the OPPOSITE sign of H1. Also, high-turnover legs historically fail fee stress (17.1x turnover
→ −8.81% ann excess at 1x fee). I therefore expect H1 to be falsified or confounded, but I will
test it as assigned and NEVER flip direction post-hoc.

**Falsification criteria (pre-registered):**
- `supports`: days ≥ 100, direction(+1) × mean IC ≥ +0.01, p ≤ 0.05.
- `opposes`: direction(+1) × mean IC ≤ −0.01 AND p ≤ 0.05 (significant opposite-sign evidence).
- otherwise `insufficient`.

**H2 (confound check).** If H1's IC is materially negative, test whether it survives
cross-sectional controls (vol10, low_turn60, ret5, log size, industry). If the controlled
residual IC collapses toward 0, the raw signal is confounded with turnover level / volatility,
not a genuine acceleration effect.

**H3 (turnover drag check).** Run /tools/backtest.py at 0x/1x/2x fees on the final factor.
Given the KB priors, even a mildly negative-IC factor will likely fail fee stress; document
implied turnover and fee sensitivity.

## Experimental log

- [exp-0] KB queries: `turnover acceleration`, `turnover spike volume shock attention`, `turn`.
  Findings: low_turn60 IC +0.0407/+0.0424 (t 7.3); liquidity-instability combo decayed to
  −0.0026 (t=−0.69) in 2022–2025 and failed fees; high-turnover legs fail 2x fees.
- [exp-1] Evaluated raw turn_accel (direction +1). Signed receipt exp-001-800176d6:
  - mean RankIC = **-0.01461**, NW t(10) = **-4.3747**, p = 1e-05, days = 3880, coverage 0.9952
  - causality prefix check: PASSED (max_abs_diff 0.0)
  - sub-periods: 2010-2016 -0.01611 (t=-3.32) / 2017-2021 -0.01385 (t=-2.32) / 2022-2025 -0.01292 (t=-1.81) — uniformly negative, no decay-into-support
  - causal regimes: high-vol IC -0.02254, low-vol IC -0.00805 (negative in both)
  - baseline correlations: ret5 0.3272, vol10 0.1885, low_turn60 0.0802
  - incremental OLS: resid(size,ind,beta) IC -0.01672 (t=-7.22); resid(full ctrl: lowturn+vol+ret5+size+ind) IC **-0.00362 (t=-1.839)**
  - implied biweekly topK ann turnover: **23.16x**

## Decision rationale after exp-1

1. **Opposite-sign evidence is statistically significant.** direction(+1) × mean = -0.01461 ≤ -0.01
   with p = 1e-05 ≤ 0.05 → pre-registered `opposes` threshold met. Rising short-term turnover
   predicts LOWER 5-day returns in CSI500 — consistent with the KB prior (low_turn60 IC +0.04)
   and with short-horizon reversal/overheating mechanics, NOT attention-driven momentum.
   Per the no-flip rule, direction stays +1 and the verdict is honest `opposes`.
2. **Confound confirmed.** After full controls (low_turn60, vol10, ret5, size, industry) the
   residual IC collapses to -0.00362 (t=-1.84, insignificant): the raw opposite-sign signal is
   mostly a proxy for turnover level / volatility / short-reversal, not an independent
   acceleration mechanism. Corr(ret5)=0.33 shows heavy overlap with short-term reversal.
3. **Turnover drag.** Implied 23.16x annual top-K turnover means even a zero-IC factor would
   bleed fees; backtest (0x/1x/2x) run to document this — see exp-2.
- [exp-2] Backtest bt-001-800176d6 (TS-CSNet V2 biweekly Top-50, CSI500 2017-2025, direction +1):
  - 0x fee Ann_Excess **-6.27%** / 1x fee **-11.85%** (IR -1.364, Sharpe -0.413) / 2x fee **-16.91%** (IR -1.996)
  - Ann_OneWay_Turnover 21.20x; ExPost_Beta 0.941; fee ladder costs ~5.3-5.6pp per 1x step
  - yearly: negative excess in 8 of 9 years (only 2021 +7.53%); worst 2019 -26.05%, 2024 -19.92%
  - diagnostics: avg holdings 52.5, delisted-locked events 476

## Final verdict: OPPOSES

Pre-registered `opposes` criterion met exactly: direction(+1) × mean IC = -0.01461 ≤ -0.01,
p = 1e-05 ≤ 0.05, days = 3880 ≥ 100. Rising 5d/20d turnover acceleration significantly
predicts LOWER 5-day returns in CSI500. Confound analysis (residual IC -0.00362, t=-1.84 after
low_turn60/vol10/ret5/size/industry controls) shows the effect is not an independent
acceleration mechanism, and 21-23x implied turnover makes any tradable use impossible —
net excess is negative even with zero fees. Direction was never flipped; no rescue variants
were evaluated.
