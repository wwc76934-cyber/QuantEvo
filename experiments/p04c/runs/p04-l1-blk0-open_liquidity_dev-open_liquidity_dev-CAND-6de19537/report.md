# Report — Liquidity Instability Factor (LIS)

## Hypothesis and pre-registration
Recorded in `notes.md` **before** any evaluation: stocks whose trading liquidity was
erratic over the past week (5-day std of Amihud-illiquidity and log-amount deviations
from their own 20-day medians) were hypothesized to earn **lower** 5-day returns
(assigned direction **−1**). Falsifier: mean RankIC > 0 with p ≤ 0.05 falsifies;
|IC| < 0.01, p > 0.05 or < 100 days → insufficient evidence. No post-hoc sign flips.

## What was tested (2 archived runs)
1. **exp-001 — raw LIS**: mean daily RankIC **+0.0104**, Newey-West t(10) = 1.38,
   p = 0.168, 466 valid days, 2022 IC +0.0064 / 2023 IC +0.0143.
2. **exp-002 — incremental test**: LIS cross-sectionally rank-residualized against
   basic volatility (10-day return std) and reversal (5-day past return). Mean daily
   RankIC **+0.0119**, t(10) = 1.55, p = 0.122; 2022 +0.0078 / 2023 +0.0159;
   high-vol days +0.0107 vs low-vol days +0.0127.

## Verdict: insufficient (and the point estimate opposes the hypothesis)
- Both runs return a **positive** mean IC — the opposite sign to the hypothesized −1 —
  but neither reaches the pre-registered evidence bar (|mean| ≥ 0.01 **and** p ≤ 0.05).
  Per the pre-registered falsifier this is **insufficient evidence**, not a confirmed
  falsification, and the claimed direction stays −1.
- The positive point estimate is remarkably **stable**: same sign in 2022 and 2023 and
  in both volatility regimes, so the result is not regime-driven noise, but it is also
  not significant (t ≈ 1.4–1.5).
- **Incremental value vs volatility/reversal: none.** After removing vol10 and ret5 the
  IC does not turn negative (it slightly increases), and the residual's rank
  correlations with the baselines drop to ~0.006–0.008, confirming the orthogonalization
  worked. Liquidity instability therefore adds no *negative* predictive content beyond
  basic volatility/reversal in this panel.

## Extreme signals vs the economic narrative
The narrative predicted extreme instability = attention-driven pops (price-up/vol-up)
that subsequently revert down. The data partially match the setup but not the
conclusion: the top-LIS decile is dominated by price-up/vol-up cells for raw LIS
(43.9%), but its 5-day forward return does **not** underperform — the Q5−Q1 spread is
**+0.14%** (raw) / **+0.12%** (residual), i.e., the most unstable-liquidity stocks
slightly *outperform* the most stable ones. A plausible reading: in CSI500 2022–23,
liquidity spikes accompanied by attention inflows were followed by mild continuation,
not reversal — the opposite of the withdrawal narrative.

## Why this negative evidence is valid
- The hypothesis, expected sign and falsifier were written **before** the first
  evaluation; the direction was never flipped after seeing results.
- Both variants (raw and orthogonalized) were pre-declared as planned checks, only two
  runs were archived (trials = 2), so there is no specification-search inflation.
- A null/opposite-sign result with ~466 daily observations and stable cross-year sign is
  informative: it rules out a *meaningfully negative* liquidity-instability premium at
  the conventional threshold, even though it cannot precisely pin down the small
  positive point estimate.

## Limitations
- Exploratory evidence only; no performance claims. RankIC magnitudes (~0.01) are small.
- Two years (2022–2023) of one market segment; results may not generalize to other
  periods, universes, or horizons.
- The measure uses amount/Amihud from daily bars; intraday liquidity dynamics
  (bid-ask, depth) are unobserved and may be where true instability premium lives.
- With p ≈ 0.12–0.17 the sign itself is not established; a longer sample could resolve it.
