# Report: Liquidity Instability Factor (LI)

## Factor definition
`LI_t = std(Δ log amount)` over the past 20 trading days (min 10 valid daily
changes), computed only on tradable stock-days, no imputation, NaN for gaps.
Higher LI = more erratic day-to-day trading liquidity (dollar volume).

## Pre-registered hypothesis (notes.md, written before evaluation)
Erratic liquidity reflects attention-driven speculative churn rather than
steady investor flow; such churn is associated with transient overpricing
that reverses. Expected sign: **-1** (higher instability → lower 5-day
returns). Falsifier: significant positive RankIC. No post-hoc sign flips.

## Primary result (exp-001, factor.py as archived)
- days = 468, mean daily RankIC = **-0.02142**, Newey-West t(10) = **-2.9873**,
  two-sided p = **0.00281**, annual mean IC: 2022 = -0.0315, 2023 = -0.0115.
- All three gates met (days ≥ 100; |mean| ≥ 0.01; p ≤ 0.05) and sign matches
  the assigned direction → verdict: **supports**.

## Stability across regimes / years
- Both years negative: 2022 -0.0315, 2023 -0.0115 (weaker in 2023 but same sign).
- Both volatility regimes negative: high-vol days -0.0289 (n=229), low-vol
  days -0.0131 (n=229). Signal is stronger in stressed markets, consistent
  with the liquidity-risk narrative, but present in both.

## Extreme signals vs. economic narrative
Top-decile LI stocks (n=23,423) are disproportionately in the
price-up/volume-up quadrant (34.5%, the dominant quadrant) — i.e. the most
liquidity-unstable names are exactly the attention-driven churners the
hypothesis describes, and they subsequently underperform. Caveat: mean
quintile 5-day returns are not monotonic (Q1 -0.00114 … Q5 -0.00134,
Q5-Q1 spread only -0.0002), so the edge is in the cross-sectional rank
ordering, not a clean monotone long-short spread.

## Incremental value vs. basic volatility / reversal (exp-002)
Baseline rank correlations of LI: vol10 = 0.335 (substantial overlap),
ret5 = 0.091, amount12 = -0.047. After cross-sectionally orthogonalizing LI
on 20d return volatility and 5d reversal, the residual is a **precise null**:
mean = -0.00096, t = -0.11, p = 0.912 (2022 -0.0126, 2023 +0.0105; regime
split -0.0159 / +0.0132). Conclusion: the raw LI signal supports the
hypothesis, but its predictive content is **not incremental** over basic
volatility and reversal controls — it largely repackages volatility-related
information. This incremental claim is honestly reported as unsupported.

## Why the negative evidence is valid
The orthogonalized test is a valid negative result, not a failure: it was
pre-specified as the incrementality check, the residual factor was
constructed before seeing its outcome, and a precise null (|mean| < 0.01,
p > 0.05) correctly maps to `insufficient` for that sub-claim. Falsification
of the main hypothesis would have required significant opposite-sign
evidence, which did not occur. Negative results here constrain what the
factor adds and prevent double-counting volatility information.

## Limitations
- Exploratory evidence only; no performance claims. Single market (CSI500
  members), 2022–2023, 5-day horizon, open(t+6)/open(t+1) forward window.
- Rank-IC significance with ~468 overlapping daily windows; Newey-West(10)
  may not fully remove overlap autocorrelation.
- LI correlates with volatility (0.335), so the "liquidity" narrative cannot
  be fully separated from a volatility story without additional controls
  (e.g. turnover level, Amihud) not tested here.
- trials = 2 (both /evaluate.py runs archived; no errored runs).
