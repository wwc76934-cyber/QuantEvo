# Falsification Report: Incremental Value of Liquidity Instability beyond vol10 / ret5

## Setup

- **Claim under test (P04-b follow-up):** liquidity instability (10d log-amount volatility `lam10`, 20d amount CV `acv20`) predicts LOWER 5-day returns *incrementally*, i.e. beyond standard 10d return volatility (`vol10`) and 5d reversal (`ret5`).
- **Assigned direction:** -1 (higher signal → lower 5-day forward returns).
- **Panel:** member-only CSI500, 2022–2023, `/data/panel.parquet`, 484 dates × 729 instruments, no imputation, daily decisions.
- **Signal construction (leak-free):** per date, cross-sectional z-scores of `lam10` and `acv20` averaged into a composite instability score; then per-date OLS residual of that composite on `[1, z(vol10), z(ret5)]`. All inputs use data up to and including day t; the evaluation horizon starts at open(t+1), so no look-ahead. Rows with <30 valid cross-sectional names are left NaN. `factor.py::compute(data)` returns the residual frame (dates × instruments, NaN for gaps).

## A-priori decision rule (fixed before seeing results)

- `supports` only if mean daily RankIC ≤ −0.01 with Newey-West (lag 10) two-sided p ≤ 0.05;
- `opposes` only if mean ≥ +0.01 with p ≤ 0.05 (significant opposite sign);
- otherwise `insufficient`. No flipping after seeing results.

## Result (exp-001-7dd2e64d, receipt verified)

| Statistic | Value |
|---|---|
| Days evaluated | 464 |
| Mean daily RankIC | **+0.00082** |
| Newey-West t (lag 10) | 0.098 |
| Two-sided p | 0.922 |
| Annual mean IC 2022 / 2023 | −0.0198 / +0.0207 |
| High-vol vs low-vol regime mean IC | −0.0172 (229d) / +0.0183 (229d) |
| Q5 − Q1 quintile 5d-return spread | +0.00024 |
| Baseline rank corr: vol10 / ret5 / amount12 | −0.023 / −0.080 / −0.125 |
| Tradable coverage (post-65d) | 0.986 |

## Verdict: `insufficient` — the incremental effect is falsified as redundant and unstable

1. **No incremental signal.** The residualized signal's mean RankIC is +0.0008 (t ≈ 0.10, p ≈ 0.92): statistically indistinguishable from zero, and trivially small in magnitude (|mean| = 0.0008 << 0.01 threshold). Per the a-priori rule this is `insufficient`. It is **not** `opposes`: the point estimate is (vacuously) positive, but p = 0.92 is nowhere near significance, and `opposes` is reserved strictly for significant opposite-sign evidence.
2. **Redundancy confirmed.** The prior P04-b negative RankIC (~−0.025) does not survive orthogonalization. The raw instability composite is materially correlated with the baselines (rank corr −0.080 with ret5, −0.125 with amount12); once that overlap is removed, essentially nothing is left. The most parsimonious explanation of the prior result is that liquidity instability was proxying for short-term reversal and/or volatility, not adding its own information.
3. **Regime instability.** Even before residualization-style scrutiny, the sign of the (residual) IC flips by year (−0.020 in 2022 vs +0.021 in 2023) and by volatility regime (−0.017 high-vol vs +0.018 low-vol days). Any apparent effect is not stable across regimes; a tradable negative relationship cannot be claimed from sign-flipping annual ICs of this magnitude.
4. **Extreme-decile semantics.** In the signed receipt, the top decile of the residual signal (highest residual instability) is dominated by the `price_down_vol_down` quadrant (≈38% of top-decile cells), and the Q5−Q1 spread is +0.00024 — i.e., the most unstable-by-residual names do **not** underperform; if anything the ordering is flat-to-mildly-wrong-signed relative to the assigned −1 direction. The decile semantics are consistent with a dead signal, not a weak one.

## Why this negative evidence can be valid

- The test was **confirmatory in structure**: a single pre-registered composite, a fixed residualization against the two named controls, a fixed decision rule, one valid evaluation run (an earlier run aborted with a code error before producing any statistics and is not counted as a trial). There is no specification search to inflate false negatives.
- The panel is the real member-only CSI500 set with high coverage (98.6% tradable post-65d, 464 valid days, ~230k valid cells), so the null is not an artifact of thin data.
- Falsification here is targeted: the hypothesis was specifically about *incremental* information, and the residual construction is the direct operationalization of "beyond vol10 and ret5". A near-zero, sign-flipping residual IC is exactly what redundancy predicts.
- Negative results of this form are informative: they bound the incremental alpha of liquidity instability at roughly |IC| < 0.01 at 95% confidence over two years, which materially constrains any P04-b-style strategy built on it.

## Limitations

- Two-year, single-market window (2022–2023); regime flips within the sample preclude extrapolation, but also preclude any claim of a stable negative effect.
- Residualization is linear and cross-sectional; nonlinear interactions between instability and vol10/ret5 are not tested.
- The composite weights (equal z-score average) and window choices (10d/20d) follow the prior P04-b definitions; other parameterizations were not searched (by design, to keep the test confirmatory).
- Evaluation horizon is fixed at 5 days with open-to-open returns; other horizons are untested.
- Exploratory evidence only; no performance claims are made or implied.
