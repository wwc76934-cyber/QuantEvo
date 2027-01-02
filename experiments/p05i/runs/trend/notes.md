# Pre-registration (sealed)

## Economic hypothesis
In the dynamic CSI 500, a stock whose close price has drifted far above its own 60-session
moving average of closes has accumulated a large positive deviation from its own recent
price level. Under a slow-diffusion / under-reaction view, such a deviation reflects
persistent information that the market has not yet fully priced, so the deviation should
positively predict the next week's cross-sectional return. The competing view is that
the deviation is simply a repackaging of short-horizon reversal (past five-day return),
in which case the predictive content should vanish once the linear effect of ret5 is
removed.

## Sign and formula
- Direction: LONG high deviation (positive sign).
- Deviation: dev_t = close_t / MA60(close)_t - 1, where MA60 is the 60-session rolling
  mean of adjusted close (hfq_close), min_periods = 60.
- Primary factor (main): z_t = cross-sectional z-score of dev_t on the active mask
  (demean and divide by cross-sectional std, ddof=0). Returns the signed primary only.
- Challenge: same primary computation, then on the identical common mask regress z_t on
  [1, ret5_t] by cross-sectional OLS per date and return the residual. ret5 = hfq_close /
  hfq_close.shift(5) - 1 with pct_change(fill_method=None).

## Universe and mask
- Active cross section: in_csi500 == 1 AND tradable == 1, current active only.
- Common finite mask applied identically to main and challenge BEFORE any cross-sectional
  operation: active AND hfq_close finite AND ret5 finite AND dev finite (60 valid closes)
  AND nuisance ret5 available. Main also requires ret5 availability (mask only, effect not
  removed).
- Minimum observations per date: 30 active names with finite dev and ret5; dates with
  fewer are left NaN. Missingness: any NaN in inputs -> excluded from that date's mask.
- No forward fill, no back fill, no winsorization, no industry/size neutralization in the
  factor itself.

## Windows
- IC sample 2010-2025; early 2010-2016, mid 2017-2021, late 2022-2025.
- IC target: adjusted open t+6 / adjusted open t+1 - 1 on tradable endpoints.
- BT: TS-CSNet V2 2017-2025 biweekly Top50, 1x and 2x cost, stress 0x/1x/2x.

## Matched experiment
- main: primary signed deviation z-score.
- challenge: one-variable cross-sectional OLS residualization of the primary factor
  against ret5 only, same dates and mask, intercept included. Tests whether the
  proposition depends on short-term reversal.

## Selection policy
- Precommitted target: main. Always select main. No post hoc sign changes or alternate
  picks. Challenge is diagnostic only.

## Exact joint rule (fixed)
Primary five-day mean Rank IC >= 0.01 AND NW t(10) >= 2, all three period IC positive,
both partial_ic (size industry beta) and full_ic (size industry low_turn60 vol10 ret5,
no beta) positive with respective t >= 2, annual excess strictly positive at both 1x and
2x, AND challenge mean_ic positive AND challenge nw_t10 >= 2. Any failed gate rejects the
JOINT proposition. No statistical rejection of a population null is claimed from a missed
hurdle.
