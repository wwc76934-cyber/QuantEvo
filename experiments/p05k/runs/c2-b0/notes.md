# Sealed research plan (written before any evaluation)

## Economic hypothesis
Underreaction / attention-driven drift in the dynamic CSI500 universe. A stock whose
recent price path has been persistently strong relative to its own recent volatility
(high risk-adjusted momentum) tends to keep drifting upward over the next week, because
investors anchor on past levels and update slowly to positive information, and because
the CSI500 membership is dominated by mid-cap names with limited analyst coverage.
Sign: positive (higher factor -> higher forward return).

## Primary formula (main)
For each security, as of close of day t, using only data up to t:
- r1 = hfq_close(t) / hfq_close(t-1) - 1
- mom20 = hfq_close(t) / hfq_close(t-20) - 1
- vol20 = std of daily returns r1 over the trailing 20 trading days (sample std, ddof=1)
- factor = mom20 / vol20  (risk-adjusted 20-day momentum, "information ratio" style)
All computations causal, vectorized, pct_change(fill_method=None), no rolling apply.
Missing values (insufficient history or zero vol) -> NaN, excluded from the cross-section.

## Universe and mask
- Dates: 2010-01-01 .. 2025-12-31 (IC evaluation window), all trading dates in panel.
- Securities: in_csi500 == 1 AND tradable == 1 at date t (current active cross section only).
- Common mask: the same boolean mask (in_csi500 & tradable & finite factor) is applied to
  the primary and the challenge variant, and the same matched history (20-day lookback)
  is required for both. No future filters.

## Target
Forward return: hfq_open(t+6) / hfq_open(t+1) - 1 (evaluated only as-of t).

## Windows
- IC 2010-2025 full sample.
- Early 2010-2016, Mid 2017-2021, Late 2022-2025.
- NW t(10) on the daily Rank IC series (Newey-West, lag 10).
- partial_ic: Rank IC after residualizing factor and forward return on size (log float_mv)
  and industry dummies (industry_id) and beta (rolling 60-day market beta vs equal-weight
  universe return), per the controller definition.
- full_ic: same but WITHOUT beta (size + industry + low_turn60 + vol10 + ret5 controls).

## Challenge (prespecified falsification / discriminating control)
Challenge variant: the same 20-day risk-adjusted momentum but computed on the
industry-neutral residual return path: factor_challenge = (mom20 - industry_mean_mom20) / vol20,
i.e. subtract the cross-sectional industry mean of mom20 at each date before dividing by
vol20. Economic motivation: if the drift is a genuine stock-specific underreaction, it
should survive removing industry-level momentum (which is a common, easily arbitraged
component); if the primary signal is merely industry momentum in disguise, the challenge
should lose its positive IC. Both variants use the identical dates, mask and matched
20-day history. Challenge is tested for retained positive signal: mean_ic > 0 AND
nw_t10 >= 2.

## Selection policy
Evaluate main first, then challenge. Always select main (the primary formula), regardless
of challenge outcome. No post hoc sign changes or alternate picks.

## Exact joint rule (fixed)
Primary five-day mean Rank IC >= 0.01 AND NW t(10) >= 2, all three period IC positive,
both partial_ic and full_ic positive with respective t >= 2, annual excess at both 1x and
2x strictly positive, AND challenge mean_ic positive AND challenge nw_t10 >= 2.
Any failed gate rejects the JOINT proposition. No claim of statistical rejection of a
population null from a missed hurdle. All data historical in-sample.
