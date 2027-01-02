# Research notes — liquidity instability factor (pre-registered)

## Hypothesis
Define daily **liquidity instability** as the rolling standard deviation (10 trading days) of
day-over-day changes in log dollar turnover: `instab_t = std_{k=0..9}( log(amount_{t-k}) - log(amount_{t-k-1}) )`,
computed per stock, NaN where the window has <8 valid observations. No imputation.

Economic narrative: stocks whose trading liquidity jumps around (episodes of speculative
crowding, news-driven bursts, fragile market-maker/liquidity-provider participation) are
characterized by disagreement and transient, unstable demand. Such names should be
over-priced at the point of instability (lottery-like attention) and subsequently earn
lower returns. Instability also proxies for liquidity-risk bearing that investors avoid.

## Expected sign
Assigned direction: **-1**. Higher instability ⇒ LOWER five-day forward returns
(open(t+6)/open(t+1)-1). Expected mean daily RankIC < 0.

## Falsifier (declared before evaluation)
The hypothesis is falsified if the mean daily RankIC is significantly POSITIVE
(mean >= +0.01 with two-sided p <= 0.05), i.e. instability predicts higher returns.
A small or statistically insignificant IC in either direction counts as
"insufficient" evidence, not as support. No sign flips after seeing results.

## Planned checks (before evaluation)
1. Raw RankIC vs 5-day forward return (mean, Newey-West t with 10 lags).
2. Incremental value: cross-sectional residualization each day against
   (a) past 20-day return volatility, (b) past 5-day return (reversal);
   residual must retain negative mean IC.
3. Stability: split mean IC by year (2022 vs 2023) and by high/low
   cross-sectional volatility regimes (median split of market-wide average vol).
4. Extremes: top-decile instability basket vs bottom-decile — narrative requires
   the top decile to underperform the bottom (monotone-ish decile profile).
