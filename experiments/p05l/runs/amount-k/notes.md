# Sealed research plan (written before any data access)

## Question
In dynamic CSI500, does the temporal concentration of recent turnover identify a signal with
five-day predictive power that survives trading costs?

## Economic hypothesis and sign
Turnover concentration = how much of a stock's recent trading activity is bunched into a few
days rather than spread evenly. Mechanism: a burst of turnover concentrated in a short window
is the footprint of attention-driven / liquidity-demand pressure (retail herding, news-driven
order flow) that is not yet fully absorbed by prices; when the burst fades, the temporary
price pressure partially reverses. Therefore the signal is expected to be NEGATIVE: stocks
whose recent turnover is more concentrated should have LOWER forward returns (short leg),
and stocks with evenly spread turnover should outperform. We take the primary factor as
minus the concentration measure so that the expected Rank IC is positive.

## Formula (primary, main)
For each stock and date t, using only turnover observed up to and including t:
- x_s = turn_{t-19+s}, s = 1..20 (20 trading sessions, most recent last)
- p_s = x_s / sum(x) (share of the 20-day turnover on day s); if sum(x) <= 0 or any x is
  NaN, or fewer than 20 valid observations, the stock is missing (NaN), never zero.
- HHI = sum_s p_s^2  (Herfindahl index of turnover shares; in [1/20, 1])
- primary = -HHI  (higher = more evenly spread turnover; expected positive IC)

## Universe and mask
Dates x securities wide panel. Active cross section at t: in_csi500 == 1 AND tradable == 1.
The same common mask (active AND all 20 turnover observations present AND finite) is used for
the primary and the challenge; missing values are preserved as NaN. No future information.
IC target: hfq_open(t+6)/hfq_open(t+1)-1 on tradable endpoints (as supplied by harness).

## Challenge (matched falsification / discriminating control)
The competing explanation is that concentration is merely a proxy for the LEVEL of turnover
(high-turnover stocks are speculative and underperform), not for its temporal shape.
Challenge variable: the same 20-day window's average turnover level, demeaned
cross-sectionally within the common mask, i.e. challenge = -zscore(mean_20(turn)) computed
on the identical dates and mask as the primary (so that the expected sign is also positive,
matching the primary's direction). This is a standalone replacement factor computed from
the same 20-day window, same mask, same missingness rules.
Discrimination: if the primary's IC is driven by turnover level, the level factor should
show comparable positive IC and NW t; if the primary carries shape information beyond level,
the primary should retain positive IC and NW t >= 2 while the level control is weaker. Both
outcomes are informative: (a) primary passes and challenge fails -> shape information is
distinct from level; (b) both pass -> concentration and level are not separated by this
test, and the primary cannot be claimed to be a shape effect. The challenge is tested for
retained positive signal (mean IC > 0 and NW t(10) >= 2) on the same dates and mask.

## Windows
- Signal window: 20 trading sessions of turnover (short enough to capture recent bursts,
  long enough to estimate concentration).
- Evaluation: IC 2010-2025; early 2010-2016, mid 2017-2021, late 2022-2025.
- Backtest: TS-CSNet V2 2017-2025 biweekly Top50, costs 0x/1x/2x.

## Selection policy
One primary (main) and one challenge, pre-specified; no post-result sign changes, no
alternate windows, no alternate picks. If the joint rule fails, the proposition is rejected.

## Exact joint rule (fixed)
Primary five-day mean Rank IC >= 0.01 AND NW t(10) >= 2; all three period ICs positive;
partial_ic (size, industry, beta) positive with t >= 2; full_ic (size, industry, low_turn60,
vol10, ret5, no beta) positive with t >= 2; annual excess strictly positive at both 1x and
2x costs; AND challenge mean_ic positive AND challenge NW t(10) >= 2. Any failed gate
rejects the joint proposition. No post hoc changes.

## Stability diagnostic
Period IC signs (early/mid/late) and market-volatility-partitioned IC (causal_high_vol_ic,
causal_low_vol_ic) as rendered by the controller; no subsample significance claims.
