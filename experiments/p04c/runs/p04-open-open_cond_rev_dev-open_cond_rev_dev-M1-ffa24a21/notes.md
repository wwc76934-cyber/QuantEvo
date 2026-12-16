# Research Notes — Conditional Short-Term Reversal (CSI500, 2022–2023)

Assigned direction: **+1** (higher signal must predict HIGHER 5-day forward returns).
Forward return definition (harness): open(t+6)/open(t+1) − 1; paired daily RankIC; Newey-West t with 10 lags.
Evidence bar: ≥100 days, |mean IC| ≥ 0.01, two-sided p ≤ 0.05.

## Pre-registered hypothesis (before first run)

H1: Classic 5-day reversal is positive-IC in the assigned direction: signal = −ret5,
ret5 = close_t/close_{t−5} − 1. Extension to be tested after the baseline: the effect is
conditional on volatility regimes (market-day level or stock level) or on liquidity instability.

## Trial log (all runs archived by /evaluate.py with code hash + fingerprint)

### Trial 1 — exp-001, H1 baseline: signal = −ret5
* Rationale: pre-registered core hypothesis; sign already flipped to match direction +1.
* Result: days 473, mean RankIC **+0.01091**, t10 0.903, p 0.366 → NOT significant.
* Independent statistics inspected:
  * Harness day-level vol split: high-vol days IC **+0.0245** (229 d) vs low-vol days **−0.0056** (229 d).
  * Annual split: 2022 +0.0256, 2023 −0.0038 → unstable across years.
  * Q5−Q1 spread +0.16%/5d; signal corr: vol10 −0.049, amount12 −0.361.
* Decision: baseline directionally as predicted but far from significance; the day-level
  regime split motivates the conditional hypothesis. Proceed to refinements.

### Trial 2 — exp-002, H2 stock-level volatility interaction: signal = rank(−ret5) × rank(vol20)
* Rationale: if reversal concentrates in high-vol stocks, scaling by stock vol rank should amplify IC.
* Result: days 468, mean RankIC **−0.02087**, t10 −1.466, p 0.143 → negative, not significant.
* Interpretation: stock-level vol scaling HURTS; the regime pattern seen in Trial 1 is a
  market-day-level phenomenon, not a cross-sectional stock-level one.
* Decision: reject stock-level vol conditioning.

### Trial 3 — exp-003, H3 liquidity-instability interaction: signal = rank(−ret5) × rank(CV(amount, 20d))
* Rationale: liquidity-instability arm of the research question; CV of daily amount is a
  scale-free instability proxy.
* Result: days 469, mean RankIC **−0.00118**, t10 −0.124, p 0.902 → indistinguishable from zero.
* Decision: reject liquidity-instability conditioning; no incremental value.

### Trial 4 — exp-004, H4 market-regime-gated reversal: −ret5 only on days with 20d market vol above its trailing 120d median (causal), NaN otherwise
* Rationale: daily RankIC is invariant to per-day scaling, so a day-level regime can only be
  exploited by changing the cross-section (gating). Gate uses only information available at close t.
* Result: days 149, mean RankIC **+0.01657**, t10 0.775, p 0.439 → positive but not significant;
  coverage flagged invalid (36% tradable coverage after gating).
* Interpretation: even the "right" days under a causal gate do not yield significant IC; the
  Trial 1 regime split (0.0245 vs −0.0056) is within sampling noise (t ≈ 0.8–0.9 either way).
* Decision: reject market-regime gating as an improver.

### Final submission — exp-005: H1 baseline re-archived as the submitted factor
* Result reproduced exactly: days 473, mean +0.01091, t10 0.9031, p 0.366, 2022 +0.0256 / 2023 −0.0038.

## Stopping reason

Stopped after 4 hypothesis trials (5 evaluation runs total):
1. No variant reached the evidence bar (all p ≥ 0.14; best-case t ≈ 1.5 in the WRONG direction).
2. Both conditional mechanisms named in the research question were tested and failed:
   stock-level vol (negative), liquidity instability (zero), market-day vol gate (ns).
3. The only positive signal (plain reversal, +0.011) is insignificant and not robust across
   years (2023 IC ≈ 0). Continuing to iterate (other gates, thresholds, sign-switching,
   combinations) would be multiple-testing noise mining on ~470 daily observations, with an
   expected max-|t| inflation that makes any "discovery" untrustworthy.
4. Budget discipline: stop while conclusions are still honest rather than tune toward significance.

## Decision integrity

* Direction was fixed at +1 before any run and never flipped after seeing results.
* Trial 2's negative t (−1.47) was NOT converted into a momentum claim; it is insignificant
  and would be a post-hoc flip.
* The final submitted factor is the pre-registered baseline, not the best-performing variant.
