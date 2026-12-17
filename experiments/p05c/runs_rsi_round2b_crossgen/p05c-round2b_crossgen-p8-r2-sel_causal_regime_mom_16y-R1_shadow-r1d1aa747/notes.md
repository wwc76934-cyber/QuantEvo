# Research Notes — sel_causal_regime_mom_16y (Tier 3, Strictly Causal Volatility-Regime Momentum)

## Pre-registered hypotheses (written BEFORE any /evaluate.py run)

Assigned direction: **+1** (long higher medium-term skip momentum).

Core signal: `mom = hfq_close.shift(20) / hfq_close.shift(120) - 1` (20d-skip, 100d-lookback medium-term momentum; strictly backward shifts only).

**H1 (primary):** Conditioning medium-term skip momentum on a *strictly causal* rolling 252-day market volatility regime (trailing vol vs its own trailing causal median — NEVER full-sample medians) improves RankIC vs the unconditional baseline, because momentum crashes cluster in high-volatility regimes.
- V0 unconditional baseline: expected weak standalone IC (~0.005 per KB fk-p05a/fk-p05b).
- V1 hard gate: keep `mom` only when trailing 252d EW-market vol < trailing 252d causal median of that vol; else 0.
- V2 soft blend: `mom * w` with `w = 1 - causal percentile rank of current vol within trailing 252d vol history` (continuous, in [0,1]).

**H2 (secondary):** Gated/blended variants retain or improve the *incremental* (residual) IC vs controls (ret5, vol10, low_turn60, mom_230_20, log_float_mv, rolling_beta60, industry), since KB shows skip-momentum's value is suppression-type (orthogonal resid t=4.08 in fk-p05b).

**H3 (strategy):** If causal gating helps IC, the TS-CSNet V2 backtest should show higher Ann_Excess/IR at similar turnover; if it does not, report honestly that causal gating fails to beat unconditional.

## Causality rules self-imposed
- All rolling stats use trailing windows ending at t (shift-free past data only).
- Regime thresholds are rolling/expanding trailing statistics of *past* vol only.
- Universe mask: `in_csi500 == 1 & tradable == 1`; inactive cells → NaN.

## Experimental log (filled as runs complete)

| # | Variant | File | Receipt mean RankIC | NW t(10) | Notes |
|---|---------|------|--------------------|----------|-------|
| 1 | V0 unconditional | f_v0_uncond.py | -0.00161 | -0.285 | p=0.776; incr resid IC 0.00977 (t=2.83); high-vol IC -0.005 < low-vol +0.001 |
| 1b | V1 first attempt | f_v1_gate.py | error | — | bool Series & DataFrame misaligned on columns → empty factor; fixed with broadcast |
| 2 | V1 hard gate | f_v1_gate.py | +0.00033 | 0.047 | 59% coverage; incr resid t=3.41; late period flips +0.011 |
| 3 | V2 soft blend | f_v2_soft.py | +0.00100 | 0.176 | BEST: incr resid IC 0.01264 (t=3.70); beats V0 on all sub-periods |

Backtests (TS-CSNet V2, Top-50 biweekly 2017-2025): V0 AnnEx 1x=-2.20% IR=-0.10 TO=7.51 (0x -0.07%, 2x -4.28%); V2 AnnEx 1x=-2.02% IR=-0.10 TO=9.88 (0x +0.08%, 2x -4.8%). Gating does NOT beat unconditional in backtest.

## Final decision
Final factor.py = V2 soft blend: best overall IC, best incremental residual IC (t=3.70), dominates V0 on every sub-period, full coverage. Verdict `insufficient` (mean 0.001, t=0.18) — honest negative on standalone IC; incremental value confirmed. |

## Decision rationale
(to be updated after each receipt)
