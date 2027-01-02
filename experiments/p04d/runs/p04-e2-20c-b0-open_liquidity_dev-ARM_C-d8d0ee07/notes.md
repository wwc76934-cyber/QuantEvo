# notes.md — pre-registration (written BEFORE any evaluation)

## Hypothesis
Liquidity-flow instability (LIQ-INST): day-to-day instability of dollar trading volume
(mean absolute change in log(amount) over the past 5 days), residualized cross-sectionally
against basic volatility (20d return std) and short-term reversal (past 5d return),
measures how erratic/unstable a stock's trading liquidity is.

## Economic narrative
Stocks whose trading volume swings erratically (independent of their price volatility and
recent return) are ones where liquidity providers demand compensation / where attention-driven
non-fundamental trading dominates. Erratic liquidity precedes adverse-selection episodes and
forced-deleveraging selling, so these stocks should underperform over the next 5 days.

## Expected sign
Factor = instability (higher = more erratic liquidity).
Assigned direction = -1: expect NEGATIVE daily RankIC vs 5-day forward return
open(t+6)/open(t+1)-1. High instability -> LOWER future returns.

## Falsifier (pre-registered)
If the residualized instability factor yields days>=100, |mean RankIC|>=0.01, p<=0.05
with POSITIVE sign (opposite to -1), the hypothesis is falsified.
If |mean|<0.01 or p>0.05, the factor has no incremental predictive content beyond
volatility/reversal -> report as insufficient (valid negative result). No sign flips.

## Regime stability plan
Split IC series by year (2022 vs 2023) and by market regime (e.g., high vs low
cross-sectional market return/vol days) and check sign consistency of mean IC.
Extreme-signal check: top-decile instability bucket should have visibly lower mean
forward return than bottom decile, matching the narrative.
