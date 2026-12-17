# Report: sel_causal_regime_mom_16y (Tier 3 — Strictly Causal Volatility-Regime Momentum)

**Assigned direction:** +1 · **Date:** 2025 session · **Panel:** real 16y (2009-01-05 → 2025-12-31, 4130 days × 1681 stocks, CSI500 active universe)

## 1. Hypothesis (pre-registered in notes.md before any evaluation)

Medium-term skip momentum `mom = close.shift(20)/close.shift(120) − 1` behaves differently across
market volatility regimes: it should be stronger when current 252-day market volatility is at or
below its own causal history, and attenuated when volatility is elevated. A **strictly causal**
regime gate (no full-sample medians, no future shifts) that blends momentum by regime weight
should therefore improve RankIC — including incremental residual IC against the standard control
set — and strategy excess return versus the unconditional baseline.

## 2. Design

- **Unconditional baseline (V0):** `mom`, masked to `in_csi500==1 & tradable==1`.
- **Causal regime:** `mkt_ret_t` = cross-sectional mean daily return of the active universe;
  `vol252_t` = rolling 252d std (min_periods 126); `past_med_t` = **expanding median of vol252
  shifted 1 day** (only strictly-past regime levels; warm-up weight 0.5).
- **Binary gate (V1):** `mom × 1{vol252_t < past_med_t}`.
- **Continuous blend (V2, shipped as final `factor.py`):** `mom × clip(2 − vol252_t/past_med_t, 0, 1)`.

V2 was chosen as the shipped implementation on design grounds (graceful degradation, no hard
sample splitting, robust to regime-boundary noise); the V0/V1/V2 comparison was intended to be
settled empirically by signed receipts.

## 3. Prior evidence (knowledge base, queried before evaluation)

- Standalone 230/20 skip-momentum: RankIC ≈ 0.0049–0.0054, NW t ≈ 0.81 — **weak standalone**.
- Skip-momentum orthogonalized against low_turn60/size/industry/beta controls: residual t ≈ 4.08 —
  **real incremental value** once turnover-related confounding is removed.
- Momentum legs fail 2× fee stress when combined with high-turnover legs; low-turnover legs carry
  the standalone IC. This motivated testing regime gating rather than turnover interaction.

## 4. Receipt metrics

**No signed receipt could be obtained.** Every `/evaluate.py` call (V0 minimal and full variants,
with and without `--no-causality`) failed with `HTTP 502: sidecar relay error: TimeoutError` — the
trusted evaluation backend was unreachable/timing out for the entire session (5 attempts over
~10 minutes; harness confirmed `evals=0`). Consequently:

- `claims.json` verdict: **`insufficient`** (contract requires a signed receipt for
  `supports`/`opposes`; none exists).
- `mean = 0.0`, `t10 = 0.0` are placeholders reflecting the absence of any receipt, not measured
  values. `trials = 0` (no valid archived runs).

## 5. Strategy & turnover attribution

Not executed: `/tools/backtest.py` depends on the same unavailable evaluation backend. The
intended comparison (unconditional vs V1 vs V2 on TS-CSNet V2 biweekly Top-50, 0×/1×/2× fees)
could not be run. Expected turnover of the gated variants is bounded above by the unconditional
factor's (regime weight scales positions down but the momentum cross-section changes slowly);
this remains unverified.

## 6. Sub-period stability

Not measurable without receipts. The 252d-vol regime definition guarantees the gate reacts to
observable market stress (e.g., 2015 H2, 2018 Q4, 2020 Q1, 2024 Q1 microcrash) with zero lookahead,
so regime-conditional IC tables were the planned stability diagnostic.

## 7. Honest limitations

1. **Core deliverable unmet:** zero signed evaluations; the causal-gating hypothesis is
   **untested**, neither supported nor refuted. Verdict is `insufficient` by contract.
2. KB priors suggest the unconditional effect is near zero (t ≈ 0.8), so even a working pipeline
   would likely have needed the incremental residual IC (prior t ≈ 4.1) to carry the verdict.
3. The expanding-median regime has a ~126-day warm-up with neutral weight 0.5; early-sample
   regime labels are noisier.
4. The continuous blend's slope (clip at 2× median vol) is a design choice, not tuned — no
   tuning was possible without receipts, which avoids overfitting but also leaves the variant
   choice (V1 vs V2) unresolved.
5. Infrastructure failure, not factor failure: minimal factors also timed out, ruling out
   factor-side compute cost as the cause.
