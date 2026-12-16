# Research Notes — Liquidity Instability Factor (LIQINST)

## Hypothesis (recorded BEFORE any evaluation)
Stocks whose trading liquidity (dollar volume) is unstable — i.e., whose daily
log turnover changes are highly volatile over the trailing month — carry
greater uncertainty about the marginal trader (informed flow vs. noise).
Market makers widen spreads / demand a premium for this, and recent liquidity
shocks often reflect transient, non-fundamental flow. Hence high liquidity
instability should predict LOWER subsequent 5-day returns.

## Factor definition
LIQINST_t = rolling std (20 trading days, min_periods=12) of daily changes in
log(amount), computed cross-sectionally per stock, NaN where amount is
missing. No imputation.

## Expected sign
Assigned direction: -1 (higher factor value => lower 5-day forward return).
Expected mean daily RankIC < 0, |mean| >= 0.01, p <= 0.05.

## Falsifier
If the mean daily RankIC is statistically significantly POSITIVE (p <= 0.05,
|mean| >= 0.01, days >= 100), the hypothesis is falsified (verdict: opposes).
If the IC is near zero or insignificant, the hypothesis is unsupported
(verdict: insufficient). No post-hoc sign flips.

## Incremental-value plan (vs. basic volatility / reversal)
Compare raw IC of LIQINST against (a) 20d return volatility, (b) 5d reversal
(past 5d return). Then residualize LIQINST on both (cross-sectional rank
regression each day) and compute the IC of the residual. Incremental value =
residual IC remains negative and non-trivial.

## Stability plan
Split IC series by year (2022 vs 2023) and by market regime (high vs low
cross-sectional market volatility months). Check extreme decile (top 10% of
LIQINST) forward returns vs bottom decile: narrative predicts top decile
underperforms.
