# Sealed research plan (written once, before any evaluation)

## Question
In the dynamic CSI 500 universe, can the day-over-day change in traded share volume
(成交股数) be turned into a five-day-horizon cross-sectional predictor whose signal
survives the precommitted joint screening + implementation rule?

## Economic hypothesis (sign)
Volume is a noisy proxy for information arrival and attention. A *sudden, large*
one-day expansion in traded shares relative to the recent norm is more consistent with
a discrete information/attention shock than with routine liquidity provision; such
shocks are hypothesised to be followed by continued drift over the next week
(under-reaction / attention-driven continuation). Therefore the predicted sign is
**POSITIVE**: names whose volume-change shock is larger should earn higher forward
five-day returns. The opposite (liquidity-provision / overreaction reversal) reading
is the main alternative explanation and is what a negative IC would indicate.

## Universe, mask, timing
- Universe: rows where `in_csi500 == 1` AND `tradable == 1` on date t (current active
  cross-section only; no future membership, no survivorship repair).
- Signal uses only information available at the close of t (volume through t,
  prices through t). Forward target is the task-specified
  `hfq_open(t+6)/hfq_open(t+1) - 1` on tradable endpoints.
- One common mask for all variants: signal non-missing, target non-missing,
  membership/tradability at t, and the matched history needed by the longest window.
  Missing values are preserved as NaN (never filled with zero); a name with any
  missing input in its window is dropped from that date's cross-section for every
  variant alike.

## Primary formula (main)
Let V_t = `volume` (traded shares). Define the log volume change over one session
    dv_t = log(V_t) - log(V_{t-1})            (NaN if either is missing or <= 0)
and its trailing 20-session mean and standard deviation (ddof=1, min_periods=20):
    mu_t = mean(dv_{t-19..t}),  sd_t = std(dv_{t-19..t}, ddof=1)
    z_t  = (dv_t - mu_t) / sd_t               (NaN if sd_t == 0 or not finite)
The primary factor is the cross-sectional z-score of z_t within the masked
cross-section on date t:
    f_t = (z_t - mean_cs(z_t)) / std_cs(z_t, ddof=1)
(degenerate cross-sections with < 5 names or zero dispersion -> all NaN).
Direction: POSITIVE (buy high volume-shock names).

## Challenge (matched, one-variable)
Residualise the frozen main factor cross-sectionally on `ret5` only, with intercept,
same dates and same mask:
    f_t = a_t + b_t * ret5_t + e_t ;  challenge signal = e_t
where ret5 = hfq_close/hfq_close.shift(5) - 1 (adjusted close, 5 sessions).
No other controls, no re-standardisation beyond OLS residual, no sign change.
Purpose: strip the cross-sectional linear influence of past five-day return so that
any remaining predictive content is not merely short-term reversal/momentum leakage.

## Windows / periods
- Signal window: 20-session trailing mean/std of daily log volume change (min 20).
- IC evaluation: 2010-2025; early 2010-2016, mid 2017-2021, late 2022-2025.
- Backtest: 2017-2025, biweekly, Top50, TS-CSNet V2, costs 0x/1x/2x.

## Matched experiment
Main and challenge are evaluated on identical dates, identical mask, identical
forward target and identical IC/t-stat machinery; the only difference is the
one-variable OLS residualisation on ret5.

## Selection policy
Precommitted: select `main` regardless of outcome. No post-hoc sign flips, no
alternative windows, no re-picking after seeing evidence. The challenge is a
diagnostic, not a candidate for selection.

## Exact joint rule (all must hold; any failure rejects the JOINT proposition)
1. Primary five-day mean Rank IC >= 0.01.
2. Primary NW t(10) of daily Rank IC >= 2.
3. All three period ICs (early, mid, late) strictly positive.
4. partial_ic (size, industry, beta controls) > 0 with NW t >= 2.
5. full_ic (size, industry, low_turn60, vol10, ret5; no beta) > 0 with NW t >= 2.
6. Annual excess return strictly positive at BOTH 1x and 2x cost.
7. Challenge: mean_ic > 0 AND NW t(10) >= 2 (residual after ret5).
No additional gates. A missed hurdle is not a statistical rejection of a population null.
