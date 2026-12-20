# Sealed research note — Dynamic CSI 500: trading activity × price trend

## 1. Economic hypothesis (stated before any data contact)

**Mechanism.** In the dynamic CSI 500 (small/mid-cap, retail-heavy, high-turnover
constituents), a *price trend* that is *confirmed by genuine trading activity*
should carry cross-sectional information that a raw momentum or raw turnover
measure alone does not. Two competing stories are deliberately put in tension:

- **H1 (informed-accumulation / confirmation).** A stock whose price has risen
  over the recent window *and* whose trading activity has expanded relative to
  its own recent norm is being accumulated by informed traders; the trend is
  backed by real participation and should continue over the next week.
- **H2 (retail-chasing / crowding).** In this universe, activity expansion
  accompanying a price rise is retail herding and crowded positioning; the
  trend is fragile and should reverse.

**Direction (pre-committed): POSITIVE.** The factor is constructed so that a
higher value = stronger *activity-confirmed uptrend*. A positive 5-day mean
Rank IC supports H1; a negative IC supports H2. No sign flip after seeing data.

## 2. Primary formula (exact)

All inputs are observed daily market fields, as-of date t only, no accounting
data (no verified point-in-time availability), no future information.

For each security i and date t, on the common active cross-section:

- `trend_i,t = hfq_close_i,t / hfq_close_i,t-20 - 1`   (20-trading-day price trend)
- `act_i,t   = mean(amount_i,t-4..t) / mean(amount_i,t-24..t-5)`  (5-day vs prior
  20-day average traded amount; a self-normalised activity expansion ratio)
- `act_rank_i,t = cross-sectional percentile rank of act_i,t` (0..1, ties average)
- `trend_rank_i,t = cross-sectional percentile rank of trend_i,t` (0..1)

**Primary factor:**
`F_i,t = trend_rank_i,t * act_rank_i,t`

Rationale for the product: it is high only when *both* the trend and the
activity expansion are high in the cross-section; it is a pure interaction
(confirmation) term, not a linear blend, so it discriminates H1 from a simple
momentum or simple turnover effect. Ranks make it scale-free and robust.

## 3. Universe, mask, windows

- Universe: `in_csi500 == 1` AND `tradable == 1`, current active cross-section
  only, evaluated as-of t. Same common mask for every variant and for the
  challenge.
- Signal dates: all dates where the common mask is non-empty; IC sample
  2010–2025 (early 2010–16, mid 2017–21, late 2022–25).
- Look-back windows: trend 20 trading days; activity short 5 days vs long 20
  days (prior, non-overlapping with the short leg).
- Target: open(t+6)/open(t+1) - 1 (5-day forward return, as specified).
- Missingness: any security missing a required input on t is excluded from the
  cross-section on t (consistent across all variants).

## 4. Matched experiment / challenge (falsification control)

**Challenge (prespecified discriminating control):** the *same* construction
but with the activity leg replaced by a **placebo / falsification activity
variable** — the cross-sectional rank of the *long-window* activity level
`mean(amount_i,t-24..t-5)` (i.e. activity *level*, not *expansion*), combined
with the same trend rank:

`C_i,t = trend_rank_i,t * level_rank_i,t`

Why it discriminates: if the primary's value comes from the *expansion*
(change) in activity confirming the trend (H1), then the level-only variant
should retain materially less (or no) positive signal. If instead the primary
is just a proxy for "high-turnover, high-trend" stocks (size/liquidity
exposure), the level variant will retain the signal and the primary is not
identifying confirmation. The challenge is evaluated on the same dates, same
mask, same target, and must itself show positive mean IC and NW t(10) >= 2 to
count as retaining positive signal.

Interpretation of both outcomes:
- Primary passes, challenge fails to retain: consistent with H1 (expansion
  carries the information).
- Both pass: the effect is not specific to activity expansion; it is a
  trend × activity-level effect (crowding/liquidity story cannot be excluded).
- Primary fails: the joint proposition is rejected regardless of the challenge.

## 5. Selection policy and exact joint rule (fixed, no post-hoc changes)

Primary is the only candidate for selection (`select main`). The joint rule:

1. Primary 5-day mean Rank IC >= 0.01
2. NW t(10) >= 2
3. All three period ICs (early, mid, late) strictly positive
4. `partial_ic` (size, industry, beta controlled) positive with t >= 2
5. `full_ic` (size, industry, low_turn60, vol10, ret5 controlled, WITHOUT beta)
   positive with t >= 2
6. Annual excess strictly positive at both 1x and 2x cost
7. Task-specific: challenge mean_ic positive AND challenge NW t(10) >= 2

Any failed gate rejects the JOINT proposition. A missed hurdle is not a
statistical rejection of a population null. No alternate picks, no sign
changes. All data are historical in-sample.

## 6. Known limitations (pre-stated)

- Rank IC is a cross-sectional association, not a causal attribution; ex-post
  beta control is not causal.
- partial/full IC are statistical residualisations, not portfolio risk
  neutralisation.
- Turnover and implied_turnover are proxies; fees alone cannot explain negative
  gross excess.
- Selection bias: the primary was chosen from a small, economically motivated
  family; the challenge is a single prespecified control, not a search.
