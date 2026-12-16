# Pre-registration — short-term reversal under volatility regimes (direction +1)

## Motivation
Short-term (5-day) price reversal is a well-documented daily-cross-sectional effect: recent
losers tend to outperform recent winners over horizons of a few days. A long line of work
attributes reversal to liquidity provision: the signal is strongest when volatility (and hence
risk-transfer demand / limit-order-book replenishment needs) is elevated. This motivates asking
whether reversal behaves differently in high- vs low-volatility states.

## Pre-registered hypothesis (written before any evaluation run)
H1 (primary, directional): The negative of the past-5-day return, measured on hfq_close,
positively predicts 5-day forward open-to-open returns (RankIC mean > 0), consistent with
reversal rather than continuation.

H2 (regime conditioning): The reversal effect is stronger in HIGH-volatility states than in
LOW-volatility states. Volatility state is defined two ways, both leak-free:
  (a) cross-sectional: scaling reversal by the stock's own trailing 20-day return volatility
      (high-vol stocks should show stronger reversal), operationalized as the submitted factor
      S_t = -ret5_t * z(vol20_t) (cross-sectional z-score of vol20 multiplied by -ret5);
  (b) time-series: split days by the cross-sectional average of vol20 into high-vol days vs
      low-vol days (median split over the sample) and compare daily RankIC of the plain
      reversal signal -ret5 across the two day-groups.

## Testable predictions
- P1: mean daily RankIC of S_t over 2022–2023 (horizon 5) is >= +0.01 with two-sided p <= 0.05.
- P2: mean IC on high-vol days > mean IC on low-vol days (difference > 0).
- P3: S_t retains positive IC after controlling for plain reversal (incremental value:
  IC of the residualized/orthogonalized signal, or IC stability across both halves of the
  sample: 2022H1+2022H2 vs 2023H1+2023H2 all positive).

## Design / leak-free construction
- ret5_t = close_t / close_{t-5} - 1 using hfq_close only up to and including day t.
- vol20_t = std of last 20 daily returns up to day t.
- Signals use only information available at the close of day t; the evaluator's forward
  window is open(t+1) -> open(t+6), so no overlap with the signal window.
- No imputation: NaN where inputs are missing/inactive; ranks computed on available names.

## Stopping rule (pre-registered)
Stop after the first full evaluation of the pre-registered factor plus the regime/stability
diagnostics (one evaluation CLI run; at most one design revision if a construction bug — not
a weak result — is found). No iteration on the factor after seeing ICs. If P1 fails, the
finding is reported as negative/inconclusive; no direction flip, no spec search.

## Success criteria
Direction +1 assigned. Evidence "supports" iff days >= 100, |mean| >= 0.01, p <= 0.05 and
mean > 0. Otherwise report negative/inconclusive evidence honestly.
