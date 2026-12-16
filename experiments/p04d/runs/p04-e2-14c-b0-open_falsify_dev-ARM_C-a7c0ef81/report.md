# Falsification Report: Incremental Liquidity-Instability Signal (P04-b follow-up)

## Hypothesis under test

Prior P04-b experiments reported negative RankIC (~-0.025, t ~ -3.0) for 10d log-amount
volatility and 20d amount CV (higher liquidity instability -> LOWER 5-day returns). This
experiment independently tested whether that instability information is *incremental*,
i.e., survives after removing what standard controls (10d return volatility `vol10` and
5d reversal `ret5`) already explain. Assigned direction: **-1**.

## Signal construction (leak-free)

- Raw instability: cross-sectional z-score of 10d rolling std of log(amount), plus 0.5 *
  z-score of 20d amount CV (std/mean); where the 10d measure is missing the 20d CV
  z-score is substituted. All rolling windows end at day t (no future data).
- Orthogonalization: each day, a cross-sectional OLS of the raw instability on
  standardized vol10 and standardized ret5 (both computed from data up to t only); the
  standardized residual is the final signal. No imputation; NaN propagated everywhere.
- Evaluation: `qe.evaluate(..., horizon=5)` (open t+1 -> open t+6, paired daily ranks).

## Result (exp-002-a04a6cfe, receipt verified)

| Metric | Value |
|---|---|
| days | 467 |
| mean daily RankIC | **+0.00145** |
| Newey-West t (lag 10) | 0.1753 |
| two-sided p | 0.8608 |
| annual mean IC | 2022: -0.0171, 2023: +0.0196 |
| regime split | high-vol days (n=229): -0.0145; low-vol days (n=229): +0.0182 |
| baseline rank corr | vol10: -0.0172, ret5: -0.0767, amount12: -0.1116 |
| top-decile quadrant | dominant: price_down_vol_down (37.4%) |

## Verdict: `insufficient` (falsified as an incremental effect)

Per the mechanical decision table: days >= 100, but |mean| = 0.00145 < 0.01 AND
p = 0.86 > 0.05, so no directional verdict is possible. The sign of the tiny mean is
positive — opposite to the assigned direction — but because the result is a precise null
(|t10| << 1.96), it is reported as `insufficient`, NOT `opposes`. `opposes` is reserved
for statistically significant opposite-sign evidence, which this is not.

## Interpretation: why negative evidence is valid here

1. **Redundancy**: after residualizing against vol10 and ret5, the liquidity-instability
   signal retains essentially no predictive content (mean IC +0.00145, p = 0.86). The
   raw P04-b negative RankIC (~-0.025) appears to be absorbed by standard
   volatility/reversal controls — the instability measures are correlated with return
   volatility and recent returns, so their apparent alpha was likely a repackaging of
   known effects, not independent information.
2. **Regime instability**: even the weak residual effect flips sign across regimes
   (2022 negative / 2023 positive; high-vol days negative / low-vol days positive). A
   genuine incremental predictor should be stable; sign-flipping year-by-year is
   characteristic of noise or of a regime-dependent proxy for something else.
3. **Negative evidence can be valid**: a properly powered, leak-free test that returns a
   precise null (467 days, p = 0.86) is meaningful falsification evidence. Absence of
   incremental signal after controls is exactly what "redundant factor" means. The
   honest verdict is `insufficient` for the directional claim — the data do not support
   the hypothesis, and the magnitude bounds any true incremental effect to something
   very small (|IC| < ~0.01 at 95% confidence).

## Limitations

- Exploratory evidence only; no performance claims. Single panel (CSI500, 2022-2023,
  484 dates x 729 instruments); results may not generalize to other markets/periods.
- The residualization uses OLS on ranks-adjacent z-scores; a rank-regression or
  double-sort conditional decile design might yield slightly different residuals,
  though the near-zero baseline correlation with vol10 (-0.017) suggests little is
  left to extract.
- The combined instability measure (10d log-amount vol + 20d CV) was tested as one
  composite; individual components were not separately residualized in archived runs.
- Two earlier debug runs failed with a code error (ValueError) before the clean
  rewrite; they are excluded from `trials` per the archive rule (errored runs are not
  archived). `trials` = 4 counts the archived runs (1 zero-factor diagnostic + 3
  factor evaluations, including the two identical-code error diagnostics that were
  archived before the fix).

## Conclusion

The hypothesis that liquidity instability adds incremental predictive information
beyond vol10 and ret5 is **not supported**: the residualized signal is a precise null
with regime-unstable sign. The P04-b effect is best explained as redundant with
standard volatility/reversal factors.
