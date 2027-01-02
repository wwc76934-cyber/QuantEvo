# Sealed research plan (written before any evaluation)

## Question
In the dynamic CSI 500 universe, can the day-over-day change in traded share volume (成交股数) be jointly validated as a five-day predictor and as a tradable signal?

## Economic hypothesis and sign
Trading volume in shares reflects investor disagreement / attention. A sharp *increase* in share volume relative to its recent five-day average (abnormal volume) is interpreted as information-driven attention that is under-reacted to in the short run, so high abnormal volume should predict *higher* forward returns over the next week (positive sign). The alternative (liquidity-provision / overreaction) would give a negative sign; we commit to positive.

## Primary formula (main)
For each stock i on date t (as-of t only, causal):
- v_i,t = volume (shares)
- log-volume change: dlogv_i,t = log(volume_t) - log(volume_{t-1}) (day-over-day change in traded shares)
- signal: S_i,t = mean over k=1..5 of dlogv_i,t-k+1  (five-day mean of daily log volume change), equivalently log(vol_t / vol_{t-5}) / 5.
- Cross-sectional rank-normalize S within the active universe on date t (pct rank minus 0.5) to get the factor. Positive factor = recent volume expansion.

## Universe and mask
Dynamic CSI 500: in_csi500 == 1 AND tradable == 1 on date t (current active cross section only). All variants (main, challenge, partial/full IC controls) use the same common mask and matched history: a stock-date is valid only if volume is available for t-5..t (six observations) and the forward target exists. Missing values dropped identically for all variants.

## Windows
- Signal lookback: 5 trading days of daily log volume change.
- Forward target: open(t+6)/open(t+1)-1 (as defined by the harness).
- IC sample: 2010-2025; early 2010-2016, mid 2017-2021, late 2022-2025.
- Backtest: TS-CSNet V2, 2017-2025, biweekly Top50, 1x and 2x cost, stress 0x/1x/2x.

## Matched experiment (challenge)
One-variable cross-sectional OLS residualization of the primary factor against the nuisance ret5 = past five-day close return (hfq_close_t / hfq_close_{t-5} - 1), with intercept, same dates and same mask. Challenge factor = residual of primary rank on [1, ret5] per date. This strips only the cross-sectional linear effect of past five-day return; it does not neutralize size, industry, beta, turnover or volatility.

## Selection policy
Only two roles: main (primary formula) and challenge (ret5 residual). No other variants are evaluated. The final experiment is the main role.

## Exact joint rule (fixed, no post hoc changes)
Primary (main) passes only if ALL hold:
1. Five-day mean Rank IC >= 0.01.
2. Newey-West t(10) of mean Rank IC >= 2.
3. All three period ICs (early, mid, late) strictly positive.
4. partial_ic (size, industry, beta controls) > 0 with t >= 2.
5. full_ic (size, industry, low_turn60, vol10, ret5; no beta) > 0 with t >= 2.
6. Annual excess return strictly positive at both 1x and 2x cost in the backtest.
7. Task-specific: challenge mean_ic > 0 AND challenge nw_t10 >= 2.

Any failed gate rejects the joint proposition. A missed hurdle is not a claim of statistical rejection of a population null. No sign flips, no alternate picks.
