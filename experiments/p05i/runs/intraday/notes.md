# Pre-registration (sealed)

## Economic hypothesis
In the dynamic CSI 500, the intraday path from open to close carries information about
short-horizon order-flow imbalance that is not contained in the overnight gap. A stock
whose price drifts UP from open to close (positive intraday return) relative to its
peers is interpreted as absorbing net buying pressure during the session; we hypothesize
that this intraday strength persists over the next week (under-reaction / slow diffusion
of intraday demand), so the cross-sectional signal is POSITIVE: higher intraday
open-to-close return predicts higher future return. Overnight returns are never used.

## Signal (primary, main)
For each date t and security i:
  intraday_ret(t,i) = hfq_close(t,i) / hfq_open(t,i) - 1
Signal = cross-sectional z-score (demean and divide by cross-sectional std, ddof=0) of
the 5-session mean of intraday_ret over t-4..t (inclusive), computed on the active
cross-section. Direction: positive (long high intraday strength).
No overnight gap enters the formula. No winsorization.

## Universe and mask
Dynamic CSI 500: in_csi500 == 1 AND tradable == 1 on date t (current active cross
section only). Both variants (main, challenge) additionally require, on the SAME dates
and securities, a joint finite mask: hfq_open and hfq_close finite for all 5 sessions
t-4..t, and ret5 (hfq_close / hfq_close.shift(5) - 1) finite at t (nuisance availability
required even in main). The identical joint finite mask is applied before any
cross-sectional operation in both variants. Minimum observations: a date enters
evaluation only if >= 30 securities pass the mask (cross-sectional z-score needs a
non-degenerate cross-section; dates with < 30 names are left NaN). Missingness: any NaN
in the 5-day intraday window or in ret5 makes the cell NaN and it is dropped from both
variants identically. pct_change(fill_method=None) semantics; no forward fill.

## Challenge (one-variable residualization)
Same primary signal value on the same mask, then per date cross-sectional OLS with
intercept: signal ~ 1 + ret5, residual = signal - fitted. ret5 = adjusted close /
adjusted close shifted 5 sessions - 1 (close-to-close, includes overnight; used ONLY as
nuisance here, never in the primary). Challenge returns residuals only. This strips the
linear influence of past-five-day close return to test whether the primary signal is
merely a short-term reversal proxy. OLS removes linear exposure, not necessarily rank
correlation.

## Matched experiment / selection policy
Roles: main (primary signed signal) and challenge (residual). One eval per role, no
repeats. Selection: always select main (precommitted target). No post hoc sign changes,
no alternate windows, no alternate aggregation.

## Fixed joint rule (all must hold; any failure rejects the joint proposition)
1. Primary five-day mean Rank IC >= 0.01.
2. NW t(10) >= 2.
3. All three period ICs (early 2010-16, mid 2017-21, late 2022-25) positive.
4. partial_ic (size, industry, beta) positive with t >= 2.
5. full_ic (size, industry, low_turn60, vol10, ret5; no beta) positive with t >= 2.
6. Annual excess strictly positive at both 1x and 2x cost.
7. Extra task condition: challenge mean_ic positive AND NW t(10) >= 2.
BT: TS-CSNet V2 2017-25 biweekly Top50, stress 0x/1x/2x. All data historical in-sample.
