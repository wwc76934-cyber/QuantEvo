# Pre-registration (written BEFORE any evaluation)

## Factor: Liquidity-Flow Instability (LFI)
- Definition: for each stock and day t, LFI_t = std over the last 5 daily observations of
  Δlog(amount) (day-over-day change in log dollar volume), requiring >= 3 valid changes
  and a current (non-NaN) amount. Scale-free, level-free: it measures the *erraticness of
  the liquidity flow itself*, not its level and not price dispersion.
- Rationale: dollar volume (amount) is the observable proxy for realized liquidity provision.

## Hypothesis
Stocks whose trading liquidity is unstable (erratic day-to-day dollar-volume flow) earn
LOWER returns over the next five trading days.

## Expected sign
-1 (assigned direction). Economic narrative: erratic liquidity reflects flighty,
attention-driven order flow — bursts of transient volume and liquidity-provider withdrawal
rather than a stable buyer base. Prices carried by unstable flow are more likely to have been
temporarily pushed up by one-sided transient demand and to drift back down over the following
week. This is a statement about the *stability of the flow*, conceptually distinct from
price volatility (dispersion of returns) and from short-term reversal (level of past returns).

## Falsifier (pre-committed, no post-hoc sign flips)
The hypothesis is falsified if any of the following hold:
1. Mean daily RankIC of LFI vs 5-day forward returns is >= 0, or positive in the majority
   of years/regimes.
2. LFI is significant raw but its *incremental* RankIC after cross-sectional orthogonalization
   against (a) 5-day reversal (past 5-day return) and (b) 20-day volatility (std of daily
   returns) is indistinguishable from zero (|Newey-West t| < 1.6) — i.e., it is repackaged
   volatility/reversal with no added content.
3. Extreme-decile behavior contradicts the narrative (e.g., the most-unstable decile does not
   underperform the most-stable decile).
A valid negative result (insufficient evidence, or significant opposite-signed IC) will be
reported as such.

## Pre-registration of evaluation #2 (incrementality) — written BEFORE running it
Evaluation #1 (raw LFI) returned mean RankIC -0.0192, NW t -3.38, p 0.0007, negative in both
years (2022: -0.0275, 2023: -0.0107) and both volatility regimes (high: -0.0248, low: -0.0140).
Raw LFI correlates ~0.22 with vol10, ret5 and amount12, so incrementality must be tested.
Evaluation #2: factor.py returns the daily cross-sectional rank-regression residual of LFI
against 5-day reversal (ret5) and 20-day volatility (vol20). Pre-committed reading:
- If the residual keeps a NEGATIVE mean RankIC with |t| >= 1.6 (ideally p <= 0.05), LFI has
  incremental value beyond basic volatility/reversal -> hypothesis supported incrementally.
- If the residual IC collapses to ~0 (|t| < 1.6), LFI is repackaged volatility/reversal ->
  the incremental claim fails (raw result stands as a correlated negative signal).
- If the residual IC is significantly POSITIVE, the hypothesis is falsified. No sign flips.

## Results log (filled in as runs completed)
- exp-001 (raw LFI): mean RankIC -0.01915, NW t -3.377, p 0.00073, 475 days. Both years and
  both vol regimes negative. Q5-Q1 spread -0.00062. Top decile dominated by price-up/volume-up
  (52%) - matches the transient-demand narrative. -> hypothesis SUPPORTED at the evidence bar.
- exp-002 (residual vs ret5 + vol20): mean -0.00917, t -1.616, p 0.106. Direction consistent
  in all cuts but below the bar -> incremental value SUGGESTIVE, NOT ESTABLISHED.
- exp-003 (verification re-run of final factor.py, RAW_ONLY=True): identical statistics to
  exp-001, confirming the submitted code reproduces the archived result.

## Evaluation protocol
- Panel: member-only CSI500, 2022–2023, daily close decisions, no imputation.
- Metric: daily cross-sectional RankIC vs open(t+6)/open(t+1)-1; Newey-West t with 10 lags;
  require >= 100 days, |mean| >= 0.01, two-sided p <= 0.05 for directional evidence.
- Stability: split mean IC by calendar year and by simple volatility regime (market-wide
  high/low vol halves); check sign consistency.
- Incrementality: residual RankIC of LFI after nonparametric (rank-regression) removal of
  reversal and volatility, evaluated with the same protocol.
