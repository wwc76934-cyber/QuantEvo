# Sealed pre-registration (notes.md — not edited after this write)

## Central question
In the dynamic CSI500 universe, does the frequency with which a stock's own daily
returns are positive over a recent history form a cross-sectional signal that
jointly passes prediction, incremental (control) and tradability screens, and
does it survive removal of the linear effect of past five-day return (ret5)?

## Economic hypothesis and sign
Under-reaction / gradual information diffusion (Hong–Stein–Stein 1999; Da–Liu–
Schaumburg 2014 "frog in the pan"): stocks whose price path is persistently
positive (many positive-return days, small individual moves) attract less
attention and under-react to good news, so they continue to drift upward.
Sign: POSITIVE cross-sectional relation between the fraction of positive daily
returns and future 5-day return. A negative result (no drift, or reversal) is
an acceptable outcome; the sign is fixed here and not changed after evidence.

## Primary formula (main)
- Daily simple return r_t = hfq_close_t / hfq_close_{t-1} - 1 (pct_change with
  fill_method=None).
- Indicator I_t = 1 if r_t > 0 else 0 (ties/NaN -> 0, NaN excluded by mask).
- Window W = 60 trading sessions (about one quarter).
- Primary factor F = mean of I_t over the last 60 sessions ending at t
  (inclusive), i.e. rolling(60, min_periods=60).mean() of I, shifted by 1 day
  so that the signal known at close of t is used for the t+1 open entry.
  Range [0,1]; higher = more frequent up days = expected higher future return.
- Direction: +1 (long high F, short low F).

## Universe and mask
- Active cross section: in_csi500 == 1 AND tradable == 1 on date t.
- Common finite mask for main and challenge: active AND F finite AND ret5
  finite AND all control fields finite (float_mv, industry_id, low_turn60,
  vol10, ret5) AND target-availability is handled by the evaluator.
- ret5 = hfq_close / hfq_close.shift(5) - 1 (adjusted close, 5 sessions).
- low_turn60 = -rolling(60, min_periods=60).mean(turn).
- vol10 = rolling(10, min_periods=10).std of daily log return
  log(hfq_close/hfq_close.shift(1)).
- Minimum observations: at least 60 valid daily returns inside the window
  (min_periods=60); no forward fill; missingness is not imputed.
- All cross-sectional operations (ranking, OLS) are done on the identical
  joint finite mask, same dates and securities, for main and challenge.

## Matched experiment (challenge)
- Challenge = primary F residualized, per date, by cross-sectional OLS with
  intercept on ret5 only (one variable), on the common mask.
- Main returns the original signed primary F (ret5 effect NOT removed).
- Challenge returns OLS residuals. Same dates, same mask, same F computation.
- Extra condition: challenge mean_ic > 0 AND NW t(10) >= 2.

## Selection policy
- Only two roles: main, then challenge. Always select main (precommitted
  target). No alternate windows, no sign flips, no post-hoc variants.

## Fixed joint rule (all must hold; any failure rejects the joint proposition)
1. Primary 5-day mean Rank IC >= 0.01.
2. NW t(10) >= 2.
3. All three period ICs (early 2010–16, mid 2017–21, late 2022–25) positive.
4. partial_ic (size, industry, beta) positive with t >= 2.
5. full_ic (size, industry, low_turn60, vol10, ret5; no beta) positive with
   t >= 2.
6. Annual excess strictly positive at both 1x and 2x cost in BT.
7. Challenge mean_ic positive AND NW t(10) >= 2.
- Economic failure (e.g. mechanism not supported, sign wrong) also rejects.
- No claim of statistical rejection of a population null when a hurdle is
  missed; a missed hurdle is a failure to pass the joint screen.
