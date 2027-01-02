# Sealed research plan (written once, before any evaluation)

## Central question
Does a cross-sectional indicator of the asymmetry of the daily return distribution
(skewness of the past 20 daily returns) in the dynamic CSI500 universe jointly satisfy
the precommitted prediction, incremental, robustness and tradability gates?

## Economic hypothesis (behavioural)
Lottery-seeking / overpricing of positively skewed stocks (Barberis-Huang 2008;
Bali-Cakici-Whitelaw 2011; Boyer-Mitton-Vorkink 2010): retail investors overweight
stocks with a right-skewed recent daily return distribution, bidding them up so that
they subsequently underperform. Hence the expected sign of the factor is NEGATIVE:
stocks with high daily-return skewness earn lower future returns. The factor is
defined so that a HIGHER factor value predicts a LOWER future return (short leg).

## Formula
For each stock on date t, using only daily simple returns r_s = close_s/close_{s-1}-1
computed with pct_change(fill_method=None) on hfq_close, over the trailing window
s = t-19 .. t (20 trading days, including t, no future data):
  m = mean(r), sd = std(r, ddof=1)
  skew = mean((r - m)^3) / sd^3
  factor = -skew   (so positive factor = left-skewed / crash-prone distribution)
A stock with a more right-skewed (lottery-like) distribution gets a lower factor
value and is expected to underperform.

## Universe
Dynamic CSI500: in_csi500 == 1 AND tradable == 1 on date t, current active cross
section only. Same common mask for all variants. Minimum 15 valid returns in the
window required; otherwise NaN.

## Windows
- Signal window: trailing 20 trading days of daily returns (ending at t).
- Evaluation: IC 2010-2025; early 2010-16, mid 2017-21, late 2022-25.
- Backtest: TS-CSNet V2, 2017-2025, biweekly, Top50, 1x and 2x cost, stress 0x/1x/2x.

## Matched experiment (challenge)
One-variable cross-sectional OLS residualization of the primary factor against the
past five-day cumulative return ret5 = close_t/close_{t-5}-1, on the same dates and
the same mask. This strips only the linear influence of the past five-day return
(short-term reversal) and tests whether the primary result depends on it.
Challenge passes iff challenge mean_ic > 0 AND nw_t10 >= 2.

## Selection policy
Precommitted: always select `main` (the primary factor). No post hoc sign changes,
no alternate picks, no window changes.

## Fixed joint rule (all must hold, else the JOINT proposition is rejected)
1. Primary five-day mean Rank IC >= 0.01
2. NW t(10) >= 2
3. All three period ICs (early, mid, late) positive
4. partial_ic (size, industry, beta) positive with t >= 2
5. full_ic (size, industry, low_turn60, vol10, ret5, without beta) positive with t >= 2
6. Annual excess strictly positive at both 1x and 2x cost
7. Challenge: mean_ic > 0 AND nw_t10 >= 2
Any failed gate rejects the JOINT proposition. A missed hurdle is not a statistical
rejection of a population null.
