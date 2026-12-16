# Pre-registered hypothesis (before any IC evaluation)

## Research question
Does short-term (5-day) price reversal behave differently under high vs low
volatility regimes in the CSI500 member panel (2022-2023)?

## Background / prior
Short-term reversal (past 5-day return negatively predicting the next 5-day
return) is a well-documented daily cross-sectional pattern. A common economic
interpretation is liquidity provision: transient price pressure from
non-informational order flow is temporarily absorbed and then reverts. Under
that view, price moves that occur with HIGH volatility are more likely to be
liquidity/overreaction-driven (larger transient component), while moves in
quiet, low-volatility names are more likely to reflect information that
persists. This predicts the reversal slope is steeper in the high-volatility
regime.

## Pre-registered hypothesis (H1, directional)
H1: The 5-day reversal effect is stronger in the high cross-sectional
volatility regime. Operationally, a daily signal defined as the NEGATIVE
past-5-day return, up-weighted when the stock's own trailing volatility is
high relative to the cross-section, has positive daily RankIC against
forward 5-day open-to-open returns, and its IC exceeds that of plain
unscaled reversal.

## Signal (leak-free, direction +1: higher predicts HIGHER 5d returns)
At each date t, using only information up to and including t (hfq_close):
- ret5  = close_t / close_{t-5} - 1                       (past 5-day return)
- vol20 = std of daily close-to-close returns over t-19..t (trailing vol)
- Cross-sectional z-score both each day: zr = z(ret5), zv = z(vol20)
- factor_t = -zr * (0.5 + max(zv, 0))   ... see factor.py for final form
  (negative reversal weight that increases with relative volatility;
  winsorized z-scores at +-3; NaN wherever inputs are NaN; no imputation)
Evaluation window open(t+1) -> open(t+6) contains no information used at t.

## Tests
1. Full-sample daily RankIC, Newey-West t (lag 10). Evidence threshold:
   >=100 days, |mean IC| >= 0.01, two-sided p <= 0.05, sign vs assigned
   direction +1.
2. Stability: split by calendar year (2022 vs 2023) and by halves; compare
   subperiod mean ICs and signs.
3. Incremental value: correlate daily IC of the vol-conditioned signal with
   daily IC of plain reversal (-zr); regression of conditioned IC on plain IC;
   check residual mean IC > 0 (does vol conditioning add information?).

## Falsification / stopping
- If mean IC < 0 or insignificant -> H1 not supported; report as
  negative/inconclusive, do not flip direction.
- Stop after: (a) directional evidence reached, or (b) 2 design iterations
  exhausted, or (c) time budget. All trials (including debug runs) counted.
