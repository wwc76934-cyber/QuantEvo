# Research Notes — dev_falsify_volshock_16y (Tier 3, Active Falsification)

## Pre-registered hypothesis (before any /evaluate.py run)
- **Signal**: `pv_mom2 = (hfq_close / hfq_close.shift(2) - 1) * (volume / volume.rolling(20).mean())`
  (2-day price momentum multiplied by volume ratio vs 20d average volume; strictly causal, no future shifts)
- **Assigned direction**: +1 (predicts HIGHER 5-day returns in CSI500)
- **Mechanism claimed by hypothesis**: volume-confirmed short-term momentum → attention/continuation.
- **Falsification predictions (pre-registered, from KB priors)**:
  1. *Opposite-sign risk*: A-share short-horizon (1–5d) reversal is dominant; KB shows skip-momentum IC ≈ +0.005 (t≈0.81) and "short-horizon reversal/cooling legs" language → I expect the raw 2-day momentum leg to load NEGATIVELY on 5d returns, so direction=+1 may be falsified as opposite-sign.
  2. *Redundancy risk*: signal is a product of a 2d return (≈ ret5 family) and a volume ratio (≈ turnover/vol10 family); expect high |corr| with `ret5` and `low_turn60`/`vol10` baselines and small residual OLS IC.
  3. *Instability risk*: volume-shock signals are event-driven; expect large sub-period IC dispersion and decay post-2021 (KB: liquidity factors decay post-2021).
  4. *Turnover destruction risk*: 2-day signals churn fast; expect implied turnover >> 6.4x threshold that KB identifies as failing 2x fees on TS-CSNet V2.
- **Decision rule (pre-registered)**: Do NOT flip direction. If receipt shows significant opposite-sign IC (direction*mean ≤ -0.01, p ≤ 0.05) → verdict `opposes`. If IC is insignificant or non-incremental after controls → `insufficient`. Only `supports` if days ≥ 100, direction*mean ≥ 0.01, p ≤ 0.05 AND incremental evidence consistent.

## Experimental log
### Trial 1 — raw assigned signal (pv_mom2, direction +1)
- Implementation: `factor.py` v1, masked to `in_csi500==1 & tradable==1`, NaN elsewhere.
- Receipt (exp-001-dc32a546, days=3880, coverage 0.9993, causality PASSED, max_abs_diff 0.0):
  - **Mean RankIC = −0.03197, NW t(10) = −9.41, p ≈ 0.0** → OPPOSITE sign to assigned +1.
  - Q5−Q1 5d return = −0.28% (top quintile of pv_mom2 UNDERPERFORMS bottom).
  - Sub-period IC: 2010–2016 −0.0566 (t −12.4), 2017–2021 −0.0122 (t −2.3), 2022–2025 −0.0134 (t −1.8) → negative in ALL periods; 15/16 years negative (only 2023 +0.0099).
  - Causal regimes: high-vol −0.0364, low-vol −0.0283 → opposite sign in both regimes.
  - Baseline corr: ret5 **0.543**, vol10 −0.00, low_turn60 0.02, mom_230_20 −0.00, size 0.03, beta −0.01.
  - Incremental OLS: after size+industry+beta controls IC −0.0322 (t −12.8); after FULL controls (low_turn60, vol, ret5, size, ind, beta) IC **−0.0192 (t −12.0)** → still significantly opposite-sign; NOT explained away by redundancy.
  - Implied biweekly TopK turnover = **22.2x/yr**.
- Backtest TS-CSNet V2 biweekly Top-50, 2017–2025 (bt-001-dc32a546):
  - Direction +1 (assigned): Ann_Excess −15.36% (1x), −9.97% (0x), −20.39% (2x); IR −1.53; turnover 21.3x; negative excess in 8/9 years.
  - Direction −1 (diagnostic only, NOT a direction flip): Ann_Excess −8.61% (1x), −2.60% (0x), −14.26% (2x); turnover 22.2x → even the reversed sign fails net of fees; turnover consumes the reversal edge.

## Decision rationale (post Trial 1)
All four pre-registered falsification checks resolved:
1. **Opposite-sign: CONFIRMED.** direction*mean = −0.032 ≤ −0.01 with p ≈ 0 → meets `opposes` contract.
2. **Redundancy: PARTIAL but not fatal.** corr(ret5)=0.54, yet residual IC after full controls remains −0.019 (t −12) → the signal carries its own NEGATIVE (reversal) information; it is not merely a repackaged ret5.
3. **Instability: NOT the failure mode.** Sign is consistently negative across all sub-periods and regimes (magnitude decays from −0.057 to −0.013, but never flips positive).
4. **Turnover destruction: CONFIRMED.** 21–22x annual turnover; assigned direction loses −15.4%/yr at 1x fees; even diagnostic reversal loses net of fees, consistent with KB threshold (>6.4x turnover legs fail 2x fees).

**Verdict: `opposes`.** The assigned +1 direction is significantly wrong-signed with stable, control-robust evidence. Per pre-registration, direction is NOT flipped; no further factor refinement is attempted because the information content itself is reversal-shaped and unexploitable net of turnover at this horizon.

## Trials used
- /evaluate.py runs: 1 (Trial 1). Backtests: 2 (assigned +1 primary; −1 diagnostic attribution only).
