# Sealed pre-registration (notes.md) — do not edit

## Economic hypothesis
Recent turnover of trading activity (成交额) across the cross-section of dynamic CSI500 constituents carries information about the *time distribution* of liquidity within a longer historical window. If a stock's recent trading amount is unusually concentrated in the most recent days relative to its own long-window average distribution (i.e. recent amount share is high / amount is "front-loaded" in time), this reflects a burst of attention/information arrival that is not yet fully incorporated into prices, and/or a temporary liquidity-demand shock that will be compensated. Conversely, stocks whose recent amount is a small share of their long-window amount distribution are "stale" / neglected.

Direction: **positive** — higher recent-amount time-concentration predicts higher next-5-day returns (cross-sectional Rank IC > 0).

## Formula (primary, `main`)
For each stock i and date t, using only data up to and including t:
- `amt_short_i,t = mean(amount[i, t-4..t])` (5-day mean amount)
- `amt_long_i,t  = mean(amount[i, t-59..t])` (60-day mean amount)
- `share_i,t = amt_short_i,t / amt_long_i,t` (recent 5-day amount as a fraction of the 60-day average daily amount; a time-distribution concentration ratio)
- `F_i,t = log(share_i,t)` (cross-sectionally rank-normalized is NOT applied; raw log ratio, then cross-sectional z-score via rank? No — keep raw log ratio; Rank IC is rank-based anyway.)
- Winsorize `F` cross-sectionally at 1%/99% quantiles per date (robustness to extreme amount spikes), then use as factor.

No turnover (`turn`) is used anywhere.

## Universe and mask
- Dynamic CSI500: `in_csi500 == 1` AND `tradable == 1` on date t (current active cross-section only).
- Common mask for ALL variants (main and challenge): finite `F`, finite nuisance `vol10`, and at least 55 valid amount observations in the trailing 60-day window (min observations = 55 of 60) and at least 5 valid in the trailing 5 days; amount > 0.
- `vol10`: 10-day realized volatility of daily returns `r = hfq_close.pct_change(fill_method=None)`, computed as rolling std (ddof=1) over trailing 10 days, requiring 10 valid returns (min_periods=10). Nuisance is used identically in main and challenge (main requires vol10 finite too).
- All rolling windows are trailing and causal; `pct_change(fill_method=None)`.

## Matched experiment
- `main`: primary factor F as above on the common mask.
- `challenge`: same primary computation F on the identical common mask, then per-date cross-sectional OLS of F on [1, vol10] (intercept + one variable), residual = challenge factor. Same dates, same mask, same missingness.

## Selection policy
Precommitted target: `main` is always selected. No post-hoc sign flips, no alternate windows, no alternate picks. Challenge is only a one-variable residualization diagnostic.

## Fixed joint rule (all must hold; any failure rejects the joint proposition)
1. Primary 5-day mean Rank IC >= 0.01.
2. NW t(10) of mean Rank IC >= 2.
3. All three period ICs (2010–16, 2017–21, 2022–25) positive.
4. `partial_ic` (size, industry, beta) positive with t >= 2.
5. `full_ic` (size, industry, low_turn60, vol10, ret5, WITHOUT beta) positive with t >= 2.
6. Annual excess strictly positive at both 1x and 2x cost (BT, TS-CSNet V2, 2017–25, biweekly Top50).
7. Task-specific: challenge mean_ic positive AND challenge NW t(10) >= 2.
8. Economic condition: mechanism must be economically coherent and not explained away by vol10 residualization.

## Falsification conditions
- If primary IC is non-positive or insignificant, or any period IC is negative, or partial/full IC fails, or excess is non-positive at 1x/2x, or challenge fails → reject joint proposition.
- If challenge residualization removes the signal entirely (challenge IC non-positive or t < 2), the effect is attributed to vol10 exposure rather than the time-distribution mechanism → reject.
- Negative result is valid; no claim of population-null rejection from a missed hurdle.
