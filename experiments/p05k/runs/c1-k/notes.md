# Sealed research notes (written before any data access)

## Central question
Does a single cross-sectional signal, the "amihud-style illiquidity / attention" proxy
defined below, jointly satisfy ALL seven historical screening conditions (primary IC,
primary NW t, three period signs, partial IC, full IC, portfolio excess at 1x and 2x,
and the challenge condition) on dynamic CSI500? A rigorous negative is acceptable.

## Economic hypothesis (mechanism)
Liquidity provision / attention premium. Stocks that are relatively illiquid and
neglected (low turnover relative to their own recent history, low traded amount per
unit of float) must offer higher expected returns to compensate holders for the cost
of exiting and for the risk of being on the wrong side of information flow. In a
liquid, institutionally crowded index like CSI500 the cross-sectional dispersion of
this premium should still be visible over a one-week horizon because price impact and
attention decay slowly.

Sign: POSITIVE. Higher signal = more illiquid / more neglected = higher expected
forward return.

## Formula (primary)
For each date t and security i, using only information available at t:
- `turn_ratio_i,t = mean(turn[i, t-19..t]) / mean(turn[i, t-59..t-20])`
  (recent 20-session average turnover relative to the prior 40-session average;
  both windows end at t, no look-ahead). Denominator guarded: if the prior mean is
  NaN or <= 0 the ratio is NaN (not zero).
- `amihud_i,t = mean( |ret_daily[i, t-19..t]| / amount[i, t-19..t] ) * 1e9`
  where `ret_daily = hfq_close.pct_change(fill_method=None)`; amount in yuan.
  Terms with NaN amount or NaN return are excluded from the mean; if fewer than 10
  valid terms the value is NaN.
- Signal = cross-sectional z-score (per date, ddof=1, over the active masked
  cross-section) of `-log(turn_ratio)` plus the z-score of `log(amihud)`.
  Equivalently: low recent turnover relative to own history AND high price impact
  per yuan traded => illiquid/neglected. Both components are winsorized at the
  1st/99th cross-sectional percentile before z-scoring.
- Final signal is a float64 DataFrame aligned to dates x securities; NaN where
  inputs are missing. No forward fill of signal across dates.

## Universe and mask
- Dynamic CSI500: `in_csi500 == 1` AND `tradable == 1` at date t (current active
  cross-section only; no future membership).
- Common mask for all variants: a security-date is included only if it is active
  at t AND has a non-NaN signal AND a non-NaN forward target. Same dates and same
  securities for main, partial, full and challenge.
- Missingness: NaN is missing, never zero. Degenerate cross-sections (fewer than 20
  valid names or zero cross-sectional std) yield NaN signal for that date.

## Windows
- IC sample: 2010-01-01 to 2025-12-31 (evaluation endpoint fixed by controller).
- Periods: early 2010-2016, mid 2017-2021, late 2022-2025.
- Target: open(t+6)/open(t+1) - 1 on tradable endpoints (adjusted open).
- Signal lookbacks: 20 and 60 sessions, all ending at t.

## Matched experiment / challenge (prespecified)
Challenge = the same signal orthogonalized to the *reversal* channel: cross-sectional
rank-residual of the primary signal on `ret5` (5-day past return) and `vol10`
(10-day log-return volatility), computed per date with intercept, then re-ranked.
Rationale: the illiquidity/neglect signal could be a repackaging of short-term
reversal (illiquid names recently fell) or of low-volatility anomaly. If the
challenge retains positive mean Rank IC with NW t(10) >= 2, the signal carries
information beyond reversal and volatility; if it fails, the primary's IC is
attributable to those channels. Same dates, same mask, same target.
Challenge condition: mean_ic > 0 AND nw_t10 >= 2.

## Selection policy
Only two roles: main (primary formula) and challenge (variant above). No other
variants, no post-hoc sign flips, no alternate windows. Select main regardless of
outcome. Backtest only the frozen main.

## Exact joint rule (all must hold; any failure rejects the joint proposition)
1. Primary five-day mean Rank IC >= 0.01.
2. Primary NW t(10) >= 2.
3. All three period ICs positive (early, mid, late).
4. partial_ic (size, industry, beta controls) positive with t >= 2.
5. full_ic (size, industry, low_turn60, vol10, ret5; without beta) positive with t >= 2.
6. Annual excess strictly positive at both 1x and 2x cost in the BT (2017-2025,
   biweekly Top50).
7. Challenge mean_ic positive AND NW t(10) >= 2.

No unstated gates. Period t tests are level tests only; no difference tests.
Residual ICs are Rank IC of linear residuals, not risk-neutral portfolios and not
causal attribution.
