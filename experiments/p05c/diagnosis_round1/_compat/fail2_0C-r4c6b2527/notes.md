# Research Notes — dev_amp_vol_16y (Tier 2)

## Task
Test whether LOWER 20-day mean intraday amplitude `-(hfq_high - hfq_low) / hfq_close`
(direction +1: low amplitude → high future return) adds **genuine incremental
predictability** over `vol10`, `low_turn60`, `log_float_mv`, and PIT `industry_id`
across 2010–2025 (real 16y CSI500 panel).

## Pre-registered hypotheses (before any /evaluate.py run)
- **H1 (standalone):** 20d mean amplitude is negatively related to 5-day forward
  returns (low-vol / anti-lottery mechanism). Expect standalone RankIC ≈ +0.02–0.05,
  NW t > 3 given 16y daily panel.
- **H2 (incremental, primary):** After cross-sectional control for vol10 (interday
  realized vol), low_turn60, log_float_mv and industry_id, the residual IC stays
  positive with p ≤ 0.05. Skeptical prior: amplitude is mechanically correlated with
  realized vol (same price moves generate both range and close-to-close variance) and
  with turnover (speculative churn inflates intraday range), so the *incremental*
  signal may be much weaker than standalone.
- **H3 (stability):** Sub-period ICs (2010–2016, 2017–2021, 2022–2025) share the same
  sign as the full-sample IC. KB warning: similar liquidity-instability signals decayed
  monotonically to ≈0 by 2022–2025.
- **H4 (economics):** If incremental IC survives, the signal must also survive the
  TS-CSNet V2 biweekly Top-50 backtest at 1x fee; a 20d-smoothed signal should have
  moderate turnover.

## Plan
1. Variant A (raw): `amp20 = -MA20( (high-low)/close )`, masked to in_csi500==1 &
   tradable==1, NaN elsewhere. Evaluate → read standalone + residual IC from receipt.
2. Variant B (neutralized): same amp20, then per-date cross-sectional OLS residual on
   [1, log_float_mv, industry dummies] (same-date cross-section only → causal).
   Evaluate → compare raw vs neutralized.
3. Decide final factor.py variant on: residual/incremental IC, sub-period stability,
   correlation profile vs vol10/low_turn60.
4. Run /tools/backtest.py on final variant.
5. Honest verdict: `supports` only if incremental evidence is real (residual IC ≥ 0.01,
   p ≤ 0.05, stable sub-periods); otherwise `insufficient`.

## Experimental log
- [setup] Schema inspected: real_16y panel, 4130 days × 1681 stocks, 2009-01-05 →
  2025-12-31. Target = 5-day open-to-open fwd return (host-side). Baselines in
  receipt: ret5, vol10, low_turn60, mom_230_20, log_float_mv, rolling_beta60.
- [kb] low_turn60 standalone IC ≈ 0.042 (t≈7.3) is the incumbent to beat
  incrementally; prior liquidity-instability combo decayed to t≈-0.69 in 2022–2025
  and failed after fees → raises the bar for H3/H4.
