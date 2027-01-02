# Sealed research notes — overnight gap and subsequent intraday drift in dynamic CSI 500

## Economic hypothesis
Overnight gaps (open(t)/close(t-1)-1) in Chinese A-shares are partly driven by
after-hours information and retail sentiment that is absorbed at the open and
partly reversed during the following session (T+1 settlement and
overreaction). We hypothesise that a large positive overnight gap is followed
by a *negative* subsequent 5-day open-to-open return (gap reversal), i.e. the
signal is the negative of the overnight gap. Direction: negative sign on gap.

## Primary formula (main)
gap(t) = hfq_open(t)/hfq_close(t-1) - 1  (causal, as-of t).
Signal S(t) = -gap(t) (cross-sectional, ranks only).
compute(d) returns S(t) aligned to dates x securities, float64, NaN where
mask is false.

## Universe and mask
in_csi500 == 1 AND tradable == 1, current active cross section only
(row-wise mask at date t). Same mask for all variants and for the challenge.
No future filters.

## Windows
Signal at t, target open(t+6)/open(t+1)-1 (5-day open-to-open return after
the gap day). IC 2010-2025; early 2010-16, mid 2017-21, late 2022-25.
Matched history: gap uses close(t-1), so the first usable signal date is the
second date of the panel; no extra lookback needed. Missingness handled by
NaN propagation and common mask.

## Matched experiment
Main: S(t) = -gap(t). Challenge (prespecified falsification/control):
the *same* overnight gap signal but computed on a matched control that
removes the overnight component — i.e. the intraday return of the gap day
close(t)/open(t)-1, with the same sign convention (negative intraday
return) and the same mask/dates. If the overnight gap carries distinct
predictive information beyond same-day intraday movement, the main signal
should retain positive IC while the intraday control should be weaker or
absent. Challenge is tested for retained positive signal: mean_ic > 0 and
nw_t10 >= 2 on the challenge factor itself (challenge = -intraday return).
Interpretation: if challenge also passes, the effect is not specific to the
overnight gap; if challenge fails while main passes, the overnight gap is
the discriminating component. Both outcomes are informative.

## Selection policy
Precommitted target: main must satisfy the FIXED JOINT RULE (5-day mean
Rank IC >= 0.01, NW t(10) >= 2, all three period IC positive, partial_ic
and full_ic positive with t >= 2, annual excess at 1x and 2x strictly
positive) AND the challenge condition (challenge mean_ic positive and
nw_t10 >= 2). No post hoc sign changes or alternate picks. Selection bias
acknowledged: in-sample historical screening.

## Exact joint rule
PASS iff:
1. main 5-day mean Rank IC >= 0.01
2. main NW t(10) >= 2
3. main early, mid, late period IC all > 0
4. main partial_ic > 0 and partial t >= 2
5. main full_ic > 0 and full t >= 2
6. main annual excess > 0 at 1x and 2x
7. challenge mean_ic > 0 and challenge nw_t10 >= 2
Any failure rejects the joint proposition.
