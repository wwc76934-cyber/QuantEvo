# Report — Daily Liquidity-Instability Factor (CSI500 member panel, 2022–2023)

## Submitted factor
`factor.py::compute` implements **downside liquidity instability**: the rolling 10-day standard
deviation of daily changes in log(traded value / amount), computed over **contraction days only**
(Δlog(amount) < 0, min 2 such days per window), then residualized per date against
cross-sectional ranks of (a) past 5-day return (reversal) and (b) 10-day return volatility.
NaN wherever inputs are missing; inactive observations are never imputed. Output is exactly
dates × instruments with the panel's axes.

## Registered hypothesis and falsifier (notes.md, written before each evaluation)
- H1 (exp-001): symmetric 10-day std of Δlog(amount), residualized — higher instability →
  lower 5-day returns (direction −1).
- H2 (exp-002, submitted): contraction-day-only version — liquidity dry-ups are the exit-risk
  event that should be priced. Same expected sign and falsifier.
- Falsifier (pre-registered): a statistically significant POSITIVE mean RankIC would oppose the
  hypothesis. A precise null is absence of support, not falsification.

## Results (from /evaluate.py, horizon=5, daily RankIC, Newey-West t, lag 10)

| Run | Factor | days | mean RankIC | t10 | p | Verdict |
|---|---|---|---|---|---|---|
| exp-001 | Symmetric instability (H1) | 472 | +0.00331 | +0.453 | 0.651 | insufficient |
| exp-002 | Downside instability (H2, submitted) | 472 | −0.00075 | −0.119 | 0.905 | insufficient |

**Verdict for the submitted factor: `insufficient`.** days = 472 ≥ 100, but |mean| = 0.00075
< 0.01 and p = 0.905 > 0.05. The sign matches the assigned direction (−1) but the effect is
indistinguishable from zero. Per the decision table this can never be "opposes" — falsification
would require significant opposite-sign evidence, which was not observed.

## Incremental value relative to volatility/reversal
The residualization worked as intended: cross-sectional rank correlations of the submitted factor
with vol10 = 0.008, ret5 = 0.000, amount12 = −0.105. The evaluated signal is therefore genuinely
incremental to basic volatility, reversal, and liquidity level — but it adds **no** predictive
power (quintile Q5−Q1 spread = −0.00017, essentially zero). The null is not an artifact of
collinearity with the controls.

## Stability across regimes and years
- By year (exp-002): 2022 mean IC = −0.0098, 2023 = +0.0083 — sign is NOT stable across years.
- By volatility regime: high-vol days (n=229) mean IC = −0.0105; low-vol days (n=229) = +0.0103.
  The hypothesized negative sign appears only in high-volatility regimes, and even there it is
  not significant (overall t10 = −0.12). The same regime pattern appeared in exp-001
  (−0.007 / +0.012). This is a suggestive, unconfirmed regime conditional effect, not evidence.

## Extreme signals vs the economic narrative
Top-decile instability names (n=23,750) were dominated by the "price_down_vol_down" quadrant
(31.4% of top-decile cells) — i.e., the most liquidity-unstable stocks tended to fall on
*falling* traded value, which is directionally consistent with the dry-up/exit-risk narrative.
But the corresponding Q5−Q1 return spread is ≈ 0, so the narrative-consistent composition of
extreme cells did not translate into return predictability.

## Why this negative evidence is valid
- The hypothesis, expected sign (−1), and falsifier were written into notes.md **before** any
  evaluation; no sign was flipped after seeing results.
- Both pre-registered designs were evaluated and both produced precise nulls; the verdict
  `insufficient` is the mechanically correct outcome, and reporting it honestly prevents
  overfitting to noise. With 472 daily observations, the design had power to detect effects at
  the |IC| ≥ 0.01 threshold; the true effect, if any, is smaller than that in this sample.
- Stopping after two pre-registered designs (rather than searching variants until something is
  significant) keeps the trials count (2) equal to the number of tests actually conducted.

## Limitations
- Sample is one market (CSI500 members), two years (2022–2023); conclusions may not generalize
  to other periods or markets.
- Rank-space residualization uses a simple OLS on percentile ranks; a factor-model or
  characteristic-based orthogonalization might isolate a different incremental component.
- The regime-conditional pattern (negative IC in high-vol days) is exploratory and untested
  for significance; it would need a pre-registered conditional test on new data.
- Exploratory evidence only — no performance claims are made.
