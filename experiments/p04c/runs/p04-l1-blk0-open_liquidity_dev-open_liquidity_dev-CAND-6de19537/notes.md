# Research notes — Liquidity Instability Factor (LIS)

## Hypothesis (recorded BEFORE any evaluation)
Stocks whose trading liquidity has been *unstable* over the past week — large day-to-day
deviations of price-impact (Amihud) illiquidity and of traded amount from their own
20-day norms — are typically under speculative/attention-driven pressure or facing
withdrawal of liquidity providers. This instability is a risk/attention signal that
predicts **lower** subsequent 5-day returns cross-sectionally.

## Measure (daily, cross-sectional)
LIS = mean of cross-sectional z-scores of two components, each computed per stock:
1. Amihud instability: 5-day std of ( log(1+1e8*|r_t|/amount_t) − 20-day median of same )
2. Amount instability: 5-day std of ( log(amount_t) − 20-day median of log amount )
Higher LIS = more erratic liquidity. Output is raw LIS (RankIC uses ranks anyway).

## Expected sign
Assigned direction: **−1** (higher instability → lower 5-day returns).
Expected mean daily RankIC < 0.

## Falsifier (pre-registered)
- If mean daily RankIC > 0 with two-sided p ≤ 0.05 → hypothesis falsified (wrong sign).
- If |mean IC| < 0.01 or p > 0.05 or < 100 days → insufficient evidence, no claim.
- No post-hoc sign flips; a valid negative result will be reported as such.

## Planned checks
- Incremental value vs basic volatility (5-day return std) and 5-day reversal:
  correlation of daily ICs, IC of LIS orthogonalized to those two.
- Stability: mean IC by year (2022 vs 2023).
- Extremes: does the top-instability decile underperform the bottom decile
  (consistent with attention/liquidity-withdrawal narrative)?

## Test 2 (pre-registered before evaluation) — incremental content
Raw LIS run 1 (exp-001): mean IC +0.0104, t=1.38, p=0.168 → insufficient; sign OPPOSITE
to hypothesis but not significant, so no falsification and no claim. LIS loads positively
on vol10 (0.10) and ret5 (0.15), so its raw signal may be contaminated by basic
volatility/reversal. Refined test of the SAME hypothesis (direction still -1, no flip):
evaluate the component of LIS orthogonalized cross-sectionally each day to vol10
(5d return std) and ret5 (5d past return). Falsifier: residual mean IC > 0 with
p<=0.05, or |IC|<0.01 / p>0.05 / <100 days → insufficient.
