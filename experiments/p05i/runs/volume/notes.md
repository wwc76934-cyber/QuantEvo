# Sealed research notes (pre-registration, no further edits)

## Central question
Does the primary formula (below) jointly meet ALL historical screening gates and implementation
conditions (fixed joint rule + task-specific challenge gate) in the dynamic CSI500 universe?

## Economic hypothesis
Mechanism: **persistence of trading activity (成交活动持续性)**. A stock whose turnover stays
elevated relative to its own recent history, and whose turnover level is persistently high
across the recent 20 sessions (not a single-day spike), is being accumulated / held by an
active investor base. Persistent activity reflects ongoing attention and information flow;
stocks with persistent high activity should continue to attract flow and earn higher
subsequent returns over the next week. Conversely, a stock whose activity has collapsed
(relative to its own 60-day norm) is being abandoned and should underperform.
Sign: **positive** (higher persistence score -> higher expected 5-day forward return).

Explicitly NOT used: overnight buy pressure (no open/close overnight decomposition), and NOT a
simple average of low turnover (the signal is a persistence/consistency measure of turnover
relative to own history, not a level of low turnover).

## Formula (primary, main)
For each stock, on each date t, using only data up to and including t:
- `turn` = daily turnover ratio (wide DataFrame).
- `r_t = turn_t / mean(turn_{t-59..t})` (60-day own-history relative turnover, causal, min 40 obs).
- `persist = mean over last 20 days of (r_t - 1)`  -> average relative activity excess.
- `consist = fraction of last 20 days with r_t > 1` -> consistency of elevated activity.
- `score = persist * consist` (both positive when activity is persistently elevated).
Cross-sectional z-score of `score` within the active universe on date t; output aligned
float64 dates x securities DataFrame, NaN where mask fails.

Universe / mask: `in_csi500 == 1` AND `tradable == 1`, current active cross-section only,
common mask for all variants, matched history (60-day lookback) and missingness.

## Windows
- IC evaluation 2010-2025; early 2010-2016, mid 2017-2021, late 2022-2025.
- 5-day forward return target; 5-day mean Rank IC; NW t(10).
- Backtest 2017-2025, biweekly Top50, TS-CSNet V2, costs 0x/1x/2x.

## Matched experiment (challenge)
One-variable cross-sectional OLS residualization of the primary factor against the specified
nuisance: **recent realized volatility** (vol10, 10-day realized volatility of returns),
same dates and same mask. Challenge factor = residual of primary score on vol10 (cross-sectional
OLS per date, intercept + vol10). Extra gate: challenge mean_ic > 0 AND nw_t10 >= 2.
This tests whether the signal depends on volatility exposure (only strips the linear vol10
component; not a causal attribution).

## Selection policy
Precommitted: always select `main`. No post-hoc sign changes, no alternate picks.

## Exact joint rule (all must hold, else reject JOINT proposition)
1. primary 5-day mean Rank IC >= 0.01
2. NW t(10) >= 2
3. all three period ICs (early/mid/late) positive
4. partial_ic (size, industry, beta) positive with t >= 2
5. full_ic (size, industry, low_turn60, vol10, ret5, WITHOUT beta) positive with t >= 2
6. annual excess strictly positive at both 1x and 2x costs
7. challenge mean_ic positive AND nw_t10 >= 2
Any failed gate rejects the joint proposition (including economic failure even with statistical
support). Distinguish prediction, mechanisms, tradability.
