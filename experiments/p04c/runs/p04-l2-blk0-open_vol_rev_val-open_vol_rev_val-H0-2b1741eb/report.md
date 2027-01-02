# Report — Short-term reversal under high vs low volatility regimes (CSI500, 2022–2023)

## What was tested
Pre-registered in `notes.md` before any evaluation. Direction fixed at **+1** (higher
signal ⇒ higher 5-day forward return), assigned, never flipped.

- **H1 (primary)**: `sig = -(close_t/close_{t-5} - 1) / vol20_t` — volatility-scaled
  5-day reversal, leak-free (uses only data through t's close; target is
  open(t+6)/open(t+1)−1). Bar: ≥100 days, mean RankIC ≥ +0.01, two-sided p ≤ 0.05
  (Newey-West, lag 10).
- **H2 (secondary)**: the reversal RankIC is higher on high market-volatility days
  than on low-volatility days (regime from trailing cross-sectional vol, leak-free).

## Results (trusted evaluation CLI, receipt-verified)

| Run | Signal | Days | Mean IC | NW t10 | p | 2022 IC | 2023 IC |
|-----|--------|------|---------|--------|---|---------|---------|
| 1 (H1) | vol-scaled reversal | 468 | +0.00907 | 0.72 | 0.471 | +0.0281 | −0.0096 |
| 2 (H2 gate) | reversal × high-vol gate | 65 | +0.00691 | 0.24 | 0.811 | +0.0272 | −0.0552 |

**H1 verdict: insufficient.** Mean IC is positive but below the pre-registered 0.01
bar and far from significance (p = 0.47). Quintile spread Q5−Q1 ≈ +0.0006 per 5 days,
economically negligible.

**Regime finding (run 1, CLI-computed split):** high-vol days mean IC = **+0.0221**
(n=229) vs low-vol days = **−0.0094** (n=229). Descriptively consistent with H2 —
reversal exists in high-volatility states and disappears (or mildly inverts) in calm
states. But this split was never significance-tested, and the direct operationalization
(run 2, hard gate) failed: only 65 informative days, IC +0.007, p = 0.81, and the
2022/2023 split flips sign (+0.027 vs −0.055). So the regime dependence is
**suggestive but not established**.

**Stability:** neither variant is stable across periods. Both are positive in 2022 and
negative in 2023 — the unconditional signal's small positive mean is driven by 2022.

**Incremental value:** the signal is −0.94 rank-correlated with plain −ret5, so
volatility scaling adds almost nothing (run 1 baseline correlations: ret5 −0.939,
vol10 −0.104, amount12 −0.335). No evidence of incremental value over plain reversal,
and plain reversal itself is not significant here.

## Stopping reasons
Pre-registered budget: the primary test plus at most one robustness rerun, within
14 model requests / 600 s. Both runs consumed; verdict rules (fixed in advance) map
both outcomes to `insufficient`. No specification search was performed beyond the two
pre-registered analyses; stopping is by rule, not by disappointment with results.

## Negative / inconclusive findings and why they are valid evidence
- The null result is **not** an artifact of look-ahead: the signal at t uses only
  information through t's close, the target starts at t+1's open, and the panel is
  member-only with inactive observations NaN (no imputation; NaN rate 3.2%).
- It is not a power artifact alone: 468 days and 233k valid cells give ample power to
  detect IC ≈ 0.02 (the high-vol-day estimate); the observed unconditional IC ≈ 0.009
  with t = 0.72 is a precise near-zero.
- The pre-registered effect-size bar (|IC| ≥ 0.01) and NW-corrected p-value guard
  against celebrating noise; the two-run budget guards against specification search.
- Therefore "short-term reversal, vol-scaled or regime-gated, does not reliably predict
  5-day CSI500 returns in 2022–2023 at daily frequency" is a valid, informative
  negative/inconclusive finding. The descriptive high-vol concentration (+0.022 vs
  −0.009) remains a hypothesis for future pre-registered work — e.g., a
  significance-tested regime interaction or longer sample — not a claim.

## Limitations
- Two years, one market, one regime-definition; regime splits are sensitive to the
  volatility estimator and threshold rule (the CLI's split and my expanding-median
  gate classified days differently, 229 vs ~33–65 effective days).
- Rank-IC evidence only; no transaction costs, capacity, or turnover analysis —
  exploratory evidence, no performance claims.
- Trials = 2; both reported. No cherry-picking: claims.json reports the primary run.
