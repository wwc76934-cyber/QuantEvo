# Sealed research note (pre-registration, written before any data access)

## Question
Does a cross-sectional "intraday strength / overnight reversal" signal in the dynamic CSI 500 universe
predict the next-week open-to-open return, and does it survive the fixed joint screening rule?

## Economic hypothesis
Daily returns decompose into an overnight component (close-to-open, driven by information arrival,
liquidity supply/demand imbalance and retail/attention flows at the open) and an intraday component
(open-to-close, driven by informed trading during continuous trading). Stocks whose recent returns
are dominated by the overnight component have been pushed by temporary, uninformed demand at the
open and should partially reverse; stocks whose recent returns are dominated by intraday trading
carry more persistent information and should continue. Therefore the *intraday* component of recent
returns should be positively related to future returns, and the *overnight* component negatively.

Primary signal (as of close of t, strictly causal):
  on_i(s) = log(open_s / close_{s-1})   (overnight return)
  id_i(s) = log(close_s / open_s)       (intraday return)
  O_i(t)  = sum_{s=t-19..t} on_i(s)     (20-day cumulative overnight log-return)
  I_i(t)  = sum_{s=t-19..t} id_i(s)     (20-day cumulative intraday log-return)
  F_i(t)  = I_i(t) - O_i(t)             (intraday minus overnight, 20 trading days)
Direction: positive. High F (strong intraday, weak overnight) is expected to outperform.

## Universe and sample
Dynamic CSI 500: in_csi500 == 1 AND tradable == 1, current active cross section only, as-of t.
All variants use the same common mask, matched 20-day history and same missingness handling
(require all 20 overnight and intraday terms non-missing; otherwise NaN).
IC window 2010-2025; early 2010-16, mid 2017-21, late 2022-25.
Target: open(t+6)/open(t+1)-1. Only as-of information is used.

## Primary formula (factor.py, role main)
F = I - O as above, 20 trading days, computed from hfq_open and hfq_close.

## Challenge / falsification variant (role challenge)
Falsification control: the same construction but with the overnight/intraday split removed, i.e.
the plain 20-day close-to-close cumulative log return C_i(t) = sum log(close_s/close_{s-1}) = I + O.
This is the standard short-term momentum/reversal benchmark. If F carries information beyond the
total return, F should keep positive IC while the total-return control is weaker or of opposite sign;
if the total return alone explains the signal, the overnight/intraday decomposition adds nothing.
Challenge is tested for retained positive signal: mean_ic > 0 AND nw_t10 >= 2 (same dates and mask).
Interpretation: challenge passes -> the plain 20-day return also predicts positively, so the
decomposition is not the source of the signal (the primary is a repackaging of short-term momentum).
Challenge fails -> the decomposition matters; the primary's signal is not simply total return.

## Matched experiment
Same dates, same mask, same target, same evaluation. main = F, challenge = C.

## Selection policy
Only main is selected (select main). No post-hoc sign changes, no alternate picks.

## Joint rule (fixed, no unstated gates)
Primary must jointly satisfy:
1. five-day mean Rank IC >= 0.01
2. NW t(10) >= 2
3. all three period ICs (early, mid, late) positive
4. partial_ic (size, industry, beta) positive with t >= 2
5. full_ic (size, industry, low_turn60, vol10, ret5; without beta) positive with t >= 2
6. annual excess strictly positive at both 1x and 2x cost
7. task-specific: challenge mean_ic positive AND challenge nw_t10 >= 2
Any failed gate rejects the joint proposition. A missed hurdle is not a statistical rejection of a
population null. All data historical in-sample.

## Stability diagnostics
Period IC signs (early/mid/late), NW t, partial/full residual IC, market-volatility grouped dates,
gross vs net excess at 0x/1x/2x, turnover (annual one-way multiple, implied_turnover proxy).
