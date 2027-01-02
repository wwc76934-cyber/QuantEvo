# Research notes — liquidity instability factor

## Hypothesis (pre-registered before first evaluation)
Stocks whose trading liquidity is unstable day-to-day (erratic turnover / dollar-volume
patterns) are harder to trade, carry higher execution-cost and adverse-selection risk,
and attract speculative flow that subsequently mean-reverts. Therefore high liquidity
instability should predict LOWER 5-day forward returns.

- Factor v1 (raw): LIQ_INSTAB = rolling 20d coefficient of variation of daily amount
  (dollar turnover), computed on raw levels, NaN where <15 valid days or amount<=0.
- Expected sign of RankIC vs 5d forward return: NEGATIVE (assigned direction -1).
- Falsifier: mean daily RankIC >= 0 (positive), or |mean| < 0.01 / p > 0.05 with
  consistent sign across 2022 and 2023 (i.e., no evidence of the hypothesized
  negative relation). No sign flips after seeing results.

## Planned checks
1. Raw factor IC (direction -1).
2. Incremental value: residualize LIQ_INSTAB cross-sectionally each day against
   basic controls — 20d return volatility (vol) and 5d past return (reversal) —
   then re-evaluate. Pre-registered expectation: residual keeps negative sign.
3. Stability: compare mean IC in 2022 vs 2023 (from annual mean IC output).
4. Extremes: top-decile instability names should be the ones driving negative IC;
   narrative = turnover spikes without persistence = speculative churn.

## Log
- Run 2 (exp-002 first attempt): execution_error (ValueError, buggy residual helper). Counts as a trial.
- Run 3 (exp-002, v2 residual): mean RankIC +0.0013, NW t 0.14, p 0.89 -> NULL.
  2022 -0.0236 / 2023 +0.0253 (sign-unstable across years). Pre-registered falsifier
  triggered: no incremental value beyond vol20/reversal. Raw v1 signal is largely
  shared with volatility (baseline corr vol10 +0.31). No sign flip; reporting as-is.

## Hypothesis v3 (pre-registered before fourth evaluation)
Spike-proneness variant: SPIKE = max(amount, 20d) / median(amount, 20d), residualized
against vol20 and ret5 (same orthogonalization as v2). Captures episodic liquidity
surges rather than general day-to-day variability — a distinct instability flavor.
- Expected sign: NEGATIVE (direction -1). Narrative: episodic turnover spikes without
  persistence = event-driven speculative churn (matches run-1 top-decile dominant
  quadrant price_up_vol_up) -> subsequent underperformance.
- Falsifier: residual mean RankIC >= 0, or |mean| < 0.01 with p > 0.05. No sign flips.
- Run 4 (exp-003, v3 spike residual): mean RankIC +0.0070, NW t 0.77, p 0.44 -> NULL.
  2022 -0.0150 / 2023 +0.0282 (sign-unstable). Falsifier triggered again.

## Final conclusion
Headline v1 (raw CV20 of amount) supports direction -1 (mean -0.0240, t -2.78,
p 0.0055; negative in both years and both vol regimes). Incremental value beyond
vol20/reversal is null for both the CV residual and the spike-proneness residual.
No post-hoc sign flips were made; negative incrementality results are reported as
valid evidence. claims.json records the v1 headline result with verdict 'supports'
and the incrementality caveat in the hypothesis string.

## Hypothesis v2 (pre-registered before second evaluation)
Incremental signal: cross-sectionally residualize LIQ_INSTAB (CV20 of amount) each day
against 20d return volatility (vol20) and 5d past return (ret5) via cross-sectional
linear regression (OLS on ranks-free raw z-scores, per date). The residual captures the
part of liquidity instability NOT explained by price volatility or short-term reversal.
- Expected sign: still NEGATIVE (direction -1). If instability is just volatility in
  disguise, the residual IC should collapse to ~0.
- Falsifier: residual mean RankIC >= 0, or |mean| < 0.01 with p > 0.05 (no incremental
  value beyond basic vol/reversal). No sign flips after seeing results.
