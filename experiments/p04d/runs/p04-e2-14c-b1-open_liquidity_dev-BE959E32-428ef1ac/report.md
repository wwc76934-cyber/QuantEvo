# Research Report: LIQ-STAB — Liquidity-Flow Instability Factor

## Factor definition
**LIQ-STAB** = rolling 20-day standard deviation (min 8 obs) of daily log changes in traded
amount: d_t = log(amount_t) − log(amount_{t−1}), computed only on observed (non-NaN, positive)
amounts. No imputation; gaps remain NaN. High value = erratic traded-dollar flow — sudden
surges and dry-ups.

## Pre-registered hypothesis (notes.md, written before any evaluation)
- **Claim:** higher liquidity instability predicts **lower** 5-day returns (assigned direction −1).
- **Mechanism (economic narrative):** erratic liquidity marks speculative attention crowding —
  herding into/out of a name. Crowded, attention-driven names mean-revert over the following
  week, and short-horizon execution risk from unstable liquidity is not compensated.
- **Falsifier (fixed in advance):** (a) positive & significant mean RankIC; (b) signal failing
  to survive orthogonalization against basic volatility/reversal (would show it is repackaged
  volatility, invalidating the *independent-mechanism* claim); (c) <100 days, |IC| < 0.01, or
  p > 0.05 → insufficient.

## Results (trusted CLI, 470 valid decision days, 729 instruments)

| Metric | Value |
|---|---|
| Mean daily RankIC | **−0.02104** |
| Newey-West t (10 lags) | **−2.9567** |
| Two-sided p | **0.00311** |
| 2022 / 2023 mean IC | −0.0307 / −0.0114 (both negative) |
| High-vol / low-vol regime IC | −0.0287 / −0.0132 (both negative) |
| Q5 − Q1 5-day return spread | −0.00018 (most-unstable quintile underperforms) |
| Baseline rank correlations | vol10: 0.335, ret5: 0.092, amount12: −0.047 |

### Incremental value test (pre-registered, run 4)
LIQ-STAB was orthogonalized per day (cross-sectional rank regression) against reversal
(past 5-day return) and volatility (20-day return std), then scored:
**mean RankIC −0.00053, t −0.06, p 0.95** — the signal **completely disappears**.
2022 residual IC −0.0135, 2023 +0.0122 (sign unstable across years).

### Extreme signals
The top decile (most unstable names) is dominated by the *price-up + volume-up* quadrant
(34.4% of top-decile cells vs 14.7% price-down/vol-up) — i.e., the most unstable names are
typically experiencing attention/price surges, consistent with the crowding story. Yet their
forward 5-day returns are not distinctively poor once volatility is controlled for.

## Verdict: **supports** (directional), with a critical caveat
The raw factor meets all pre-registered directional thresholds: negative mean IC (−0.021),
significant (p = 0.003), consistent sign across both years and both volatility regimes.
However, per falsifier (b), the **narrative of an independent instability mechanism is NOT
validated**: after removing reversal and volatility exposure, IC ≈ 0. LIQ-STAB's predictive
power is almost entirely its 0.335 rank correlation with return volatility — it is better
viewed as a liquidity-flavored repackaging of volatility than a new signal.

## Why negative evidence may be valid here
The orthogonalization result is a *valid negative result*, not a failure of the experiment:
it cleanly rules out the hypothesis that liquidity instability carries return information
beyond basic volatility/reversal in this panel. Falsification is how the prior space gets
pruned — knowing LIQ-STAB adds nothing incrementally prevents wasted capacity on a redundant
factor, and the pre-registered falsifier made this outcome interpretable before the data
was seen (no post-hoc sign flips or goalpost moving occurred; the raw directional result
was reported exactly as hypothesized).

## Limitations
- Exploratory evidence only; no performance claims. Single market (CSI500), 2022–2023,
  one 5-day horizon; no transaction-cost or capacity analysis.
- Rank-orthogonalization removes monotonic baseline exposure; nonlinear interactions with
  volatility/reversal are not tested.
- The residual run's distribution (q05 ≈ −209, q95 ≈ 204) shows heavy tails from the
  regression residual scale; rank IC is rank-based and unaffected, but magnitude
  comparisons of raw residual values are not meaningful.
- Trials count (4) includes one env-var retry that re-scored the raw factor and one
  execution-error run (a since-fixed duplicate-column bug in the residual code).
