# Report: Short-term reversal under high vs low volatility regimes (CSI500, 2022-2023)

## Pre-registered hypothesis (notes.md, written before any run)
Reversal is stronger in high-volatility regimes. Operationalized as
`signal = -ret5 * pct_rank(vol20)` where ret5 = close(t)/close(t-5)-1 and
vol20 = std of daily returns over the last 20 days ending at t (cross-sectional
percentile rank each day). Direction assigned: +1 (higher signal -> higher 5-day returns).
Evaluation horizon: open(t+6)/open(t+1)-1, paired daily ranks, leak-free (info up to t only, no imputation).

## Main result (pre-registered signal, run 1)
- days = 458, mean daily RankIC = **+0.01202**, Newey-West t10 = **1.0548**, p = **0.292**
- Annual split: 2022 mean IC +0.0220 vs 2023 +0.0026 -> **unstable across periods**
- Evaluator regime diagnostic: high-vol-day mean IC **+0.0241** (229 days) vs low-vol-day **-0.0001** (229 days)

## Incremental value vs plain reversal (run 2, baseline `-ret5`)
- days = 473, mean = +0.01091, t10 = 0.9031, p = 0.366
- Vol-weighting improves mean IC only marginally (+0.01202 vs +0.01091) and t only 0.90 -> 1.05.
  No convincing incremental value; both variants are statistically insignificant.

## Verdict: `insufficient` (applied mechanically)
days >= 100 and |mean| >= 0.01 hold, but p = 0.292 > 0.05, so the three-gate rule for a
directional verdict fails. Sign matches the assigned direction (+1), so this is NOT `opposes`.

## Interpretation
- Directionally consistent with H1: the signal is positive, and the evaluator's own day-level
  regime split shows reversal IC concentrated on high-volatility days (+0.0241 vs ~0). This is
  suggestive but does not clear the significance bar.
- Instability: nearly all of the effect comes from 2022; in 2023 the vol-weighted signal is
  essentially flat (+0.0026) and plain reversal turns negative (-0.0038).

## Stopping reasons (pre-registered)
- Stopped after the single pre-registered evaluation plus one baseline run for the incremental
  check, exactly as pre-registered. No re-specification, no direction flip, no additional
  variants tried after seeing results. Total archived runs: 2 (trials = 2).

## Negative / inconclusive findings, stated plainly
- The vol-regime amplification of short-term reversal is **not statistically established** in
  this panel: t10 = 1.05, p = 0.29.
- Incremental value of volatility weighting over plain reversal is negligible and insignificant.
- Cross-period stability fails (2022 vs 2023), so even the point estimate should not be trusted
  as a persistent property.

## Why the negative evidence may be valid
- Sample size is non-trivial: 458 evaluation days x ~490 valid cells/day (~226k paired ranks),
  giving reasonable power to detect |IC| ~ 0.01; the observed effect barely reaches that
  magnitude with high variance, and the null interval includes zero.
- The design was fixed before evaluation (no garden-of-forking-paths inflation), and the
  baseline comparison independently shows the same weak, insignificant pattern — a consistent
  null across two related specifications.
- A precise null here is evidence of *absence of exploitable support*, not proof the phenomenon
  cannot exist: one market (CSI500), two years (2022-2023), one operationalization of
  "volatility regime" (20d realized vol percentile), and a 5-day horizon. Different regime
  definitions (e.g., market-level VIX-like regimes), horizons, or universes could differ.

## Limitations
- Exploratory evidence only; no performance or live-trading claims.
- 2022-2023 CSI500 only; regime split relies on the evaluator's day-level vol classification.
- RankIC with t10=1.05 leaves the sign itself uncertain (p=0.29 two-sided).
