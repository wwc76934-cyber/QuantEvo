# Sealed research plan (written before any evaluation)

## Economic hypothesis
In the dynamic CSI500 universe, short-horizon (one-week) returns are driven partly by
transient liquidity-demand pressure: stocks that recently absorbed unusually heavy
trading (high turnover relative to their own recent norm) carry a liquidity-provision
premium and tend to underperform over the next week as the pressure decays. The
primary signal is therefore a *short-term turnover shock*: recent turnover minus a
longer trailing baseline turnover, standardized cross-sectionally. Sign: NEGATIVE
(high turnover shock -> lower forward return).

## Primary formula (main)
For each date t and security i, using only data up to and including t:
- s_turn5 = mean(turn, last 5 sessions)  (min_periods=3)
- s_turn60 = mean(turn, last 60 sessions) (min_periods=40)
- shock = s_turn5 / s_turn60 - 1   (NaN if either missing or baseline <= 0)
- signal = -shock  (so higher signal = lower recent turnover shock = expected higher return)
Cross-sectional z-score within the active mask is NOT applied in compute; the raw
signed signal is returned (ranking is rank-based and invariant to monotone scaling).
All operations causal; turn is observed daily market data (no accounting fields).

## Universe and mask
Dates x securities panel. Active cross-section at t: in_csi500 == 1 AND tradable == 1
AND signal finite AND forward target finite (hfq_open(t+6)/hfq_open(t+1)-1, both
endpoints tradable). Same mask for main and challenge. No future filters.

## Windows
IC evaluation 2010-2025; early 2010-2016, mid 2017-2021, late 2022-2025.
BT 2017-2025 biweekly Top50 (TS-CSNet V2), 1x and 2x costs.

## Challenge (prespecified discriminating control / falsification variant)
Alternative explanation: the turnover shock is merely a proxy for short-term
reversal in price (ret5) or for volatility. Discriminating control: the *residual*
turnover shock after removing the cross-sectional linear exposure to the specified
controls (size, industry, low_turn60, vol10, ret5) — i.e. the full_ic control set —
computed as the residual of the signed primary signal regressed cross-sectionally
on those controls with intercept, then ranked. If the turnover-shock signal is
genuinely about turnover pressure rather than price reversal, the residual should
retain positive Rank IC with NW t >= 2. If the residual IC vanishes, the signal is
not distinguishable from reversal/volatility/size/industry exposure.
Challenge = challenge(d, primary): residual of primary on [size, industry dummies,
low_turn60, vol10, ret5] with intercept, cross-sectionally per date, NaN preserved,
min 20 valid obs per date, OLS via lstsq; residual returned as the challenge signal.
Same dates and mask as main (mask applied by controller).

## Selection policy
Main is always selected (exp1). Challenge is a diagnostic, not a candidate.

## Exact joint rule (fixed)
Primary five-day mean Rank IC >= 0.01 AND NW t(10) >= 2; all three period IC positive;
partial_ic and full_ic positive with respective t >= 2; annual excess at 1x and 2x
strictly positive; AND challenge mean_ic positive AND nw_t10 >= 2. Any failure
rejects the joint proposition. No post hoc sign changes.

## Interpretation of both outcomes
- Challenge passes: turnover shock carries information beyond reversal/vol/size/industry
  linear exposure (still not causal attribution).
- Challenge fails: cannot separate the signal from those exposures; joint proposition rejected
  even if main passes.
