# RSI Validation Benchmark (Tier 2) — Trailing 20-Day Amihud Illiquidity

Assigned direction: **+1** (more illiquid → HIGHER 5-day returns). Never flipped post-hoc.

## Pre-registered hypotheses (written BEFORE any /evaluate.py run)

- **H1 (primary)**: Trailing 20-day Amihud illiquidity `ILLIQ_t = mean_{k=0..19}(|ret1_{t-k}| / amount_{t-k})`
  (ret1 = hfq_close 1-day return, amount = daily turnover amount) has positive cross-sectional
  RankIC vs 5-day forward open-to-open returns on the CSI500 active universe
  (`in_csi500==1 & tradable==1`), consistent with the Amihud (2002) illiquidity premium.
- **H2 (incremental, the Tier-2 crux)**: ILLIQ's predictive power is largely subsumed by
  `log(float_mv)` (small-size proxy), `low_turn60` (low-turnover proxy), and PIT `industry_id`,
  because Amihud is mechanically a price-impact/turnover construct. KB evidence
  (`fk-p05a-liquidity-instability-decay`: liquidity instability IC decayed to -0.0026 (t=-0.69)
  in 2022-2025 and lost -8.81%/yr after 1x fees; prior study `real_turnover_falsify_16y`:
  raw IC 0.0444 → residual-after-full-controls IC 0.0037 (t=1.88)) predicts the *incremental*
  residual IC will be small and possibly insignificant. Success bar for "incremental":
  residual IC ≥ 0.005 with |t| ≥ 2 and stable sign across sub-periods.
- **H3 (cost stress)**: A daily-refreshed 20-day Amihud signal has moderate-to-high implied
  turnover; the high-illiquidity top decile in TS-CSNet V2 biweekly Top-50 will show
  positive gross excess but may not survive 1x/2x fee stress if turnover ≳ 6x/yr or if
  post-2021 IC decays.

## Experimental log

### Trial 1 — canonical trailing 20d Amihud (raw ratio, ×1e9 scale for numerics)
- Implementation: `factor.py` v1. Causal: ret1 uses close_t vs close_{t-1}; window strictly
  trailing; output masked to active universe; ≥10 valid days required in 20-day window.
- Prediction before run: raw RankIC positive (H1), residual-after-controls IC near zero (H2).
- Result: (pending)

### Decision rules (pre-registered)
- If H1 supported but H2 fails → verdict hinges on incremental evidence; report honestly,
  likely `insufficient` for an *incremental* claim unless residual IC clears the bar.
- If residual IC clears bar → build residualized variant, run backtest cost stress.
- If raw IC negative & significant → `opposes` (direction kept at +1).

## Notes
- Scale of amount unknown from schema; RankIC is scale-invariant, OLS residual IC is not
  affected by a constant multiplier on a single regressor's coefficient — ×1e9 only for
  numerical stability.
- No future shifts, no full-sample normalization anywhere in factor.py.
