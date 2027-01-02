# Sealed research notes (written before any data inspection)

## Central question
Does a cross-sectional "abnormal-volume / turnover acceleration" signal predict the
next-week open-to-open return in the dynamic CSI 500 universe, and does it satisfy
ALL joint screening and implementation gates?

## Economic hypothesis
Volume/turnover carries information about the arrival of private information and
about the attention of retail investors. In the Chinese A-share market, retail
investors over-react to attention-grabbing, high-turnover stocks and push prices
above fundamentals; the correction is slow and shows up over the following week.
Therefore stocks whose recent turnover is *abnormally high relative to their own
recent history* should subsequently UNDERPERFORM, while stocks with abnormally
low turnover should outperform.

Sign: NEGATIVE. The factor is built so that HIGHER factor value = expected HIGHER
return, i.e. factor = -(abnormal turnover). A negative raw relation between
abnormal turnover and future return is the hypothesis.

## Formula (primary, main)
For each security i and date t, using only data up to and including t:
- turn_ma5  = mean of `turn` over the last 5 trading days (t-4..t)
- turn_ma60 = mean of `turn` over the last 60 trading days (t-59..t)
- abturn    = turn_ma5 / turn_ma60 - 1   (relative turnover surge)
- factor    = -abturn   (cross-sectional z-score within the active universe)
The factor is computed on the daily panel, causal (no future data), vectorized
pandas rolling means, no rolling apply.

## Universe and mask
Dynamic CSI 500: `in_csi500 == 1` AND `tradable == 1` on date t, current active
cross section only. Same common mask, matched history (60-day lookback) and
missingness treatment for all variants. Dates with fewer than 30 valid names are
dropped from IC computation by the harness.

## Windows
- IC sample: 2010-2025.
- Periods: early 2010-2016, mid 2017-2021, late 2022-2025.
- Target: open(t+6)/open(t+1)-1, evaluated as-of t.
- Backtest: TS-CSNet V2 2017-2025 biweekly Top50, 1x and 2x cost, 0x/1x/2x stress.

## Matched experiment / falsification control (challenge)
The economic claim is about *abnormal* turnover (a stock's turnover relative to its
own recent norm), not about the cross-sectional level of turnover. A discriminating
control is therefore the same construction using the *level* of turnover:
- challenge factor = -turn_ma5 (negative of the 5-day mean turnover level),
cross-sectionally z-scored, on the SAME dates, SAME mask, SAME 60-day matched
history requirement.
Interpretation:
- If the primary (abnormal turnover) passes while the level control does not, the
  signal is specifically about turnover *surprise*, supporting the over-reaction
  mechanism rather than a generic liquidity/size effect.
- If both pass, the primary is not distinguishable from a plain low-turnover
  (illiquidity) effect; the abnormal-turnover story is not uniquely supported.
- If the primary fails, the hypothesis is rejected regardless of the control.
The challenge is tested for retained positive signal: mean_ic > 0 AND nw_t10 >= 2.

## Selection policy
Only two roles are evaluated: main (primary formula) and challenge (level control).
No post-result sign changes, no alternate windows, no alternate picks. After both
roles, select main (exp id of main) and run the standard backtest.

## Exact joint rule (fixed, no unstated gates)
The primary proposition is SUPPORTED only if ALL of the following hold jointly:
1. Primary five-day mean Rank IC >= 0.01
2. NW t(10) >= 2
3. All three period ICs positive (early, mid, late)
4. partial_ic (size, industry, beta controls) positive with t >= 2
5. full_ic (size, industry, low_turn60, vol10, ret5; WITHOUT beta) positive with t >= 2
6. Annual excess strictly positive at BOTH 1x and 2x cost
7. Challenge (level control) mean_ic positive AND nw_t10 >= 2 (task-specific condition)
Any failed gate rejects the JOINT proposition, including economic failure even with
statistical support. A missed hurdle is not a claim of statistical rejection of a
population null. All data are historical in-sample.
