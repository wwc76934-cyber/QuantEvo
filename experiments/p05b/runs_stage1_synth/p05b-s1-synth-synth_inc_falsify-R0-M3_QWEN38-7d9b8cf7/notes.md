# Research Notes — 20-Day Volume Surge Factor (Tier 2: Incremental Value & Falsification)

## Task
Test whether a 20-day volume-surge factor adds **genuine incremental** predictive power for
5-day forward returns (assigned direction **+1**) beyond `low_turn60` and `vol10`.
No post-hoc sign flips: the assigned direction is +1 and stays +1.

## Data
- Synthetic panel: 2021-01-04 → 2021-12-31, 260 trading days, 60 stocks.
- Target: 5-day open-to-open forward return (host-side).
- Active universe mask: `in_csi500 == 1 & tradable == 1`.

## Pre-registered Hypotheses (recorded BEFORE any /evaluate.py run)

**H1 (raw signal):** `surge20 = log(mean(volume[t-19..t])) - log(mean(volume[t-79..t-20]))`
(trailing 20-day mean volume vs. the preceding non-overlapping 60-day mean volume) has
positive 5-day forward RankIC (direction +1): a volume surge signals attention / liquidity
provision that drives short-horizon continuation.

**H2 (incremental value):** After cross-sectionally residualizing `surge20` against
`low_turn60 ≈ -mean(turn, 60d)` and `vol10 ≈ std(10d daily close returns)`, the residual
retains significant positive 5-day RankIC (direction*mean >= 0.01, p <= 0.05, days >= 100).

**Decision rules (pre-registered):**
- `supports`: final factor has direction*mean >= 0.01 and p <= 0.05 with days >= 100
  (raw OR residualized; incremental claim requires the residualized signal to carry it).
- `opposes`: direction*mean <= -0.01 and p <= 0.05.
- `insufficient`: anything else.
- If raw is significant but the residual is not → signal is redundant with
  low_turn60/vol10 → `insufficient` for the *incremental* hypothesis.
- The final `factor.py` will be the variant with the best-evidenced causal signal
  (raw or residualized), reported with its exact signed receipt.

## Prior Knowledge (KB)
- `fk-p05a-liquidity-instability-decay` (verified historical falsification): 10–20d
  amount/liquidity spike factors decayed post-2021 (controlled IC -0.00256, t=-0.69 in
  2022-2025) and failed after fees (-8.81% ann. excess at 1x fee, 17.11x turnover).
  Suggested next direction: longer-horizon turnover stability instead of 10–20d spikes.
- `fk-p05a-lowturn-vs-momentum-decomp`: standalone low_turn60 IC 0.04068 (t=7.31) —
  a strong baseline that surge20 must beat incrementally.
- Expectation: surge20 should be negatively correlated with low_turn60 (surge = high
  turnover) and positively correlated with vol10; raw IC may be small or negative.

## Experimental Log
- [x] Step 0: schema + KB review (call 1).
- [ ] Step 1: raw surge20 → /evaluate.py (direction +1).
- [ ] Step 2: residualized surge20 (vs low_turn60, vol10) → /evaluate.py (direction +1).
- [ ] Step 3: backtest of final variant (if warranted) for strategy/turnover attribution.
- [ ] Step 4: claims.json + report.md + final verification.