# Pre-registration — Short-term reversal under volatility regimes (direction +1)

## Motivation
Classic 5-day equity reversal: stocks that underperformed over the past week tend to
outperform over the next week (liquidity-provider / overreaction correction effect).
Literature suggests the effect concentrates in high-volatility states, where
overreaction and liquidity provision premia are larger. We test this on the CSI500
member-only daily panel (2022–2023).

## Pre-registered hypothesis (H1, primary)
**Volatility-scaled short-term reversal positively predicts 5-day forward returns.**
Signal (higher => HIGHER future 5-day return, direction +1):

    r5   = close_t / close_{t-5} - 1                (hfq close)
    vol  = std of daily close returns, last 20 obs (min 10)
    sig  = -r5 / vol

Prediction: mean daily RankIC of `sig` vs open(t+6)/open(t+1)-1 is **positive**,
with |mean| >= 0.01, >= 100 days, two-sided p <= 0.05 (Newey-West, lag 10).

## Pre-registered secondary question (regime split)
Does reversal behave differently in high- vs low-volatility regimes? Regime defined
**leak-free** at t by the trailing cross-sectional mean of `vol` (20d stock vols known
at t), split at its expanding median (past days only). H2: RankIC is higher in the
high-vol regime than in the low-vol regime. This is exploratory; H1 verdict does not
depend on H2.

## Pre-registered incremental check
Compare RankIC of `sig` against plain unscaled reversal `-r5`. Incremental value =
improvement in |mean IC| and t. Reported even if not significant.

## Decision rules (fixed before running)
- Direction fixed at +1 (assigned). No flipping after seeing results.
- Verdict `supports` iff days>=100, mean>=+0.01, p<=0.05.
- Verdict `opposes` iff days>=100, mean<=-0.01, p<=0.05.
- Otherwise `insufficient` (or `unidentifiable` if data cannot support the test).
- Stopping: max 14 model requests / 600s; stop early after first valid evaluation of
  the pre-registered signal plus at most one pre-specified robustness rerun; no
  specification search beyond the regime split and incremental check defined above.

## Negative-evidence validity
A null or negative result here is informative because the test is leak-free
(signal at t uses only information up to t's close; target is t+1 open to t+6 open),
uses paired daily ranks on a filtered member-only panel, and requires a pre-registered
effect size (|IC|>=0.01) with NW-corrected significance. Failure under these conditions
is valid evidence against tradability of the effect at daily frequency in 2022–2023,
not merely an artifact of look-ahead or multiple testing.
