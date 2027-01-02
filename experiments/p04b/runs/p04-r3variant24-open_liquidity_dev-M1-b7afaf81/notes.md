# Notes — liquidity instability factor (recorded BEFORE evaluation)

## Hypothesis (pre-registered)
Daily measure of instability in trading liquidity, proxied by the rolling 20-day
coefficient of variation (std/mean) of daily dollar volume (`amount`), computed
only from data up to and including day t (no look-ahead; min 10 obs).

Claim: stocks whose trading liquidity is unstable (high relative volatility of
dollar volume over the past month) earn LOWER returns over the next five days
(open t+1 -> open t+6).

## Expected sign
Direction = -1 (assigned). RankIC(mean CV_20, fwd 5d return) should be NEGATIVE.

## Falsifier
If the mean daily RankIC is significantly POSITIVE (|mean|>=0.01, p<=0.05 with
positive sign), the hypothesis is falsified and I will NOT flip the sign — the
result stands as negative evidence for the pre-registered claim.

## Economic mechanisms (ex-ante)
1. Adverse-selection / informed-trading channel: liquidity that swings wildly
   suggests episodic informed or strategic trading; market makers widen spreads
   after instability, and prices may drift down as liquidity providers withdraw.
2. Speculative-churn / attention channel: bursts of turnover concentrated in
   unstable names resemble retail/attention-driven speculation; such crowding
   tends to mean-revert downward over multi-day horizons.
3. Alternative mechanism that would produce the OPPOSITE sign (price-pressure /
   reversal): a liquidity drought often coincides with recent selling pressure
   and price declines; if instability mostly flags oversold names, the
   5-day horizon could show positive returns (rebound), i.e. a positive IC.

## Extreme-signal check (to run after evaluation, aggregate only)
Inspect the top/bottom decile of the signal: do high-instability names also show
high contemporaneous volatility / recent drawdowns (supporting the pressure
story) or high turnover with stable prices (supporting the churn story)?

## Limitations
- CV of amount is sensitive to volume spikes from single block trades.
- 2022–2023 CSI500 member panel only; regime-specific.
- Exploratory: one specification, no multiple-testing correction beyond that.
