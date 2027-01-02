# Research notes — liquidity instability factor

## Hypothesis (pre-registered before any evaluation)
**H1:** Cross-sectional instability of trading liquidity — measured as the 20-day rolling
standard deviation of daily Amihud price-impact (|ret|/amount), orthogonalized each day
against (a) past 20-day return volatility and (b) past 5-day reversal return —
predicts **lower** 5-day forward returns (open(t+6)/open(t+1)-1).

## Expected sign
Direction = **-1** (higher instability → lower future returns).

## Economic narrative
Stocks whose liquidity is unstable (erratic price impact / turnover) impose higher and
more uncertain trading costs, attract attention-driven noisy order flow, and carry
elevated funding/exit risk. Rational investors require compensation, so these stocks
should underperform stable-liquidity stocks over the following week. The orthogonalization
ensures the signal is not just repackaged return volatility or short-term reversal.

## Falsifier (decided in advance)
- If mean daily RankIC over >=100 days is **positive** with two-sided p <= 0.05 → hypothesis
  falsified (would imply instability is compensated *negatively*, e.g. lottery/attention
  premium). **No sign flips allowed.**
- If |t| < ~1.96 / p > 0.05 → insufficient evidence; report as valid negative/weak result.
- If the signal is significant but loses all significance after orthogonalization against
  volatility/reversal → no incremental value; claim downgraded to "unidentifiable/incremental".

## Evaluation plan
1. Raw instability factor IC (sanity, not the headline).
2. Orthogonalized (residual) factor IC → headline test vs direction -1.
3. Stability: mean IC by year (2022 vs 2023) and by half-year.
4. Extremes: mean forward 5d return of top vs bottom decile of instability — should match
   narrative (top decile underperforms).
