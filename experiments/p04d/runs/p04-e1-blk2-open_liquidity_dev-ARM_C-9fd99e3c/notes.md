# Pre-registered hypothesis (written BEFORE any evaluation)

## Factor: Liquidity Instability (vol-of-volume)
Daily measure of instability in trading liquidity:
`LI_t = std(Δ log amount) over the past 20 trading days`
where Δ log amount is the day-over-day change in log dollar trading volume
(amount). NaN days are left as gaps (no imputation); a stock-day needs at
least 10 valid daily changes in the 20-day window, else NaN.

## Hypothesis
Stocks whose trading liquidity is erratic (large day-to-day swings in dollar
volume) exhibit attention-driven, speculative churn rather than steady
investor flow. Such churn is associated with transient overpricing
(attention buying, disagreement without information) that subsequently
reverses, and with unpriced liquidity risk at the stock level.

## Expected sign
Assigned direction = **-1**: higher liquidity instability → LOWER five-day
returns (negative daily RankIC vs. open(t+6)/open(t+1)-1).

## Falsifier
The hypothesis is falsified if the daily RankIC of LI is statistically
significantly POSITIVE (mean >= +0.01, p <= 0.05, days >= 100), i.e. erratic
liquidity predicts HIGHER subsequent returns. A precise null (|mean| < 0.01
or p > 0.05) counts as absence of support, not falsification. No post-hoc
sign flips will be made.

## Incremental-value plan
Compare against (i) basic volatility (20d std of daily returns) and
(ii) basic reversal (past 5d return). Report the RankIC of LI after
cross-sectional orthogonalization on those two controls, plus
regime/year stability (2022 vs 2023, and by market volatility halves).
