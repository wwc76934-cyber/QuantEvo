# Pre-registered research note (sealed)

## Central question
In dynamic CSI 500, does the position of the close within the day's high-low range
(close-location value, CLV) constitute a cross-sectional factor that jointly passes
prediction, incremental, robustness and tradability screens?

## Economic hypothesis (conjecture, not causal claim)
CLV = (close - low) / (high - low) in [-1, 1] measures where the close sits in the
intraday range. A close near the high (CLV high) is conjectured to reflect persistent
buying pressure / information absorption during the session that carries over to the
next few sessions; a close near the low reflects selling pressure. Sign: POSITIVE
(higher CLV -> higher forward return). This is a conjecture about order-flow
persistence, not a verified mechanism.

## Formula (primary, main)
clv_t = (hfq_close_t - hfq_low_t) / (hfq_high_t - hfq_low_t), where denominator > 0;
otherwise NaN. No smoothing, no winsorization, no cross-sectional standardization
(Rank IC is invariant to monotone transforms). Main returns the original signed
primary only; ret5 is used only to build the common mask, its effect is NOT removed.

## Universe and mask
Dynamic CSI 500: in_csi500 == 1 AND tradable == 1, current active cross-section only.
Common finite mask applied identically to main and challenge BEFORE any
cross-sectional operation: in_csi500==1, tradable==1, finite clv, finite ret5
(adjusted close / adjusted close shifted 5 sessions - 1, pct_change(fill_method=None)),
finite forward target (hfq_open[t+6]/hfq_open[t+1]-1 on tradable endpoints), and
finite nuisance ret5 (same series). Minimum observations: at least 30 valid names per
date for an IC to be computed; dates with fewer are dropped. Missingness: no
forward-fill, no interpolation; NaN propagates. History: 2009 data used only for
warm-up of ret5; evaluation 2010-2025.

## Challenge (nuisance residualization)
Challenge = cross-sectional OLS of primary clv on [1, ret5] on the identical common
mask, same dates, same mask; returns residuals only. One-variable linear
residualization against past five-day close return ret5.

## Windows and periods
IC 2010-2025; early 2010-2016, mid 2017-2021, late 2022-2025. Forward target
t+6 open / t+1 open - 1. NW t(10) on daily Rank IC. partial = residual of signal on
size, industry, beta; full = residual on size, industry, low_turn60, vol10, ret5
(without beta). BT: TS-CSNet V2 2017-2025 biweekly Top50, 1x and 2x costs, stress
0x/1x/2x.

## Matched experiment
main and challenge share identical dates, mask, target and IC code; only the
challenge residualizes. Selection policy: always select main (precommitted target);
no post hoc sign changes or alternate picks.

## Seven economic decision criteria (separate from data-quality checks)
1. Prediction: five-day mean Rank IC >= 0.01 and NW t(10) >= 2.
2. Incremental (partial): partial_ic > 0 with t >= 2.
3. Incremental (full): full_ic > 0 with t >= 2.
4. Robustness: all three period ICs positive.
5. Tradability 1x: annual excess at 1x strictly positive.
6. Tradability 2x: annual excess at 2x strictly positive.
7. Challenge: mean_ic positive AND nw_t10 >= 2 (extra condition).

## Data-quality checks (not economic gates)
Coverage of active cross-section, prefix/history availability, finite mask consistency.

## Exact joint rule
Primary five-day mean Rank IC >= 0.01 AND NW t(10) >= 2, all three period IC positive,
both partial_ic and full_ic positive with respective t >= 2, annual excess at both 1x
and 2x strictly positive, AND challenge mean_ic positive AND nw_t10 >= 2. Any failed
gate rejects the joint proposition. No unstated gates.
