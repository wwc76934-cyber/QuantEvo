# Pre-registration (sealed)

## Question
In dynamic CSI500, does the share of the recent largest single-day absolute return in the historical path form a cross-sectional factor that jointly satisfies prediction, incrementality, robustness and tradability?

## Economic hypothesis and sign
A stock whose recent path is dominated by one large single-day move (a jump / news-driven repricing) has a larger part of its recent return that is not backed by a persistent, slowly-diffusing information flow. Under gradual-information-diffusion and attention-driven overreaction, such jump-dominated stocks should underperform over the next week, while stocks whose recent movement is spread smoothly across days (diffusive, persistent information) should outperform. Sign: NEGATIVE (higher jump share -> lower expected forward return). Direction = -1.

## Formula (primary, signed)
- r_t = hfq_close_t / hfq_close_{t-1} - 1 (pct_change(fill_method=None)).
- Window W = 20 trading sessions: r over t-19..t.
- M_t = max_{s in W} |r_s| (largest single-day absolute return in the window).
- P_t = sum_{s in W} |r_s| (total absolute path length in the window).
- jump_share = M_t / P_t, in (0, 1]; undefined (NaN) if P_t == 0.
- Primary signal = -jump_share (negative sign as pre-registered).
- Rationale for W=20: one trading month, long enough to contain a typical event day, short enough to be "recent".

## Universe, timing, mask
- Dynamic CSI500: in_csi500 == 1 AND tradable == 1, evaluated on each date's current active cross-section.
- Inputs cast to float64. Common mask for BOTH variants: active AND finite primary AND finite ret5 (ret5 = hfq_close/hfq_close.shift(5)-1), AND at least 30 names on the date. No other control availability filter.
- History: 20 sessions of returns required (first valid signal at the 21st session of the panel); ret5 requires 5 sessions. Missingness: any NaN inside the 20-day window makes the signal NaN for that date (no filling, no forward fill). Same mask, dates and history for main and challenge.
- No forward information in signal or mask.

## Matched experiment
- main: returns the original signed primary (-jump_share) on the common mask; ret5 is NOT removed in main.
- challenge: on the identical common mask, cross-sectional OLS of the primary on [1, ret5] per date (axis=0), returns residuals. One-variable residualization only.
- Extra challenge gate: challenge mean Rank IC > 0 AND NW t(10) >= 2.

## Selection policy
- Only two roles: main, challenge. Always select main. No post hoc sign changes, windows or alternate picks.

## Joint rule (all must hold, else reject the joint proposition)
1. Primary five-day mean Rank IC >= 0.01.
2. Primary NW t(10) >= 2.
3. All three period ICs (2010-16, 2017-21, 2022-25) positive.
4. partial_ic (size, industry, beta) positive with t >= 2.
5. full_ic (size, industry, low_turn60, vol10, ret5; no beta) positive with t >= 2.
6. Annual excess strictly positive at both 1x and 2x costs (BT TS-CSNet V2 2017-25 biweekly Top50).
7. Challenge mean Rank IC > 0 and NW t(10) >= 2.
