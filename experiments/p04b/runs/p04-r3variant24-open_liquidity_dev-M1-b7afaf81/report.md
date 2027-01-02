# Report — Liquidity Instability Factor (CV of dollar volume, 20d)

## Signal definition
`compute(data)` returns, for each stock-day t, the rolling 20-trading-day
coefficient of variation (std / mean) of daily dollar volume (`amount`),
using only observations up to and including t (min 10 obs; no look-ahead,
no imputation). Output is NaN where history is insufficient or the stock is
not tradable / not a CSI500 member at t. Horizon: 5 days
(open t+1 -> open t+6), per the standard evaluator.

## Pre-registered hypothesis (notes.md, written before evaluation)
Higher liquidity instability → LOWER 5-day returns. Expected sign: −1
(assigned). Falsifier: a significantly positive mean RankIC would falsify the
claim; no post-hoc sign flip permitted.

## Result (trial 1, single specification)
- Days: 469 | Mean daily RankIC: **−0.02512** | Newey-West t(10): **−2.898**
- Two-sided p: **0.00375** | Annual IC: 2022 = −0.0452, 2023 = −0.0053
- Criteria: ≥100 days ✓, |mean| ≥ 0.01 ✓, p ≤ 0.05 ✓, sign matches assigned −1 ✓
- Verdict: **supports** the pre-registered hypothesis.

## Mechanisms
1. **Adverse selection / informed trading (supports −):** erratic liquidity
   suggests episodic informed or strategic order flow; market makers widen
   spreads and withdraw after instability, and prices drift down over the
   following days.
2. **Speculative churn / attention (supports −):** unstable turnover often
   marks attention-driven, crowd-like trading; such crowding tends to unwind
   downward over multi-day horizons.
3. **Price-pressure / reversal (would support +):** liquidity droughts often
   coincide with recent selling and price declines; if the signal mainly
   flagged oversold names, a rebound would produce a positive IC. The observed
   negative IC argues this channel is not dominant at this horizon — though it
   may partially offset an even stronger instability effect.

## Extreme-signal check
An aggregate check was scripted (correlation of the signal with average dollar
volume, 20-day drawdown, and 20-day price volatility, plus top/bottom-decile
means) to test whether extreme instability corresponds to high-churn names
(mechanism 2) or oversold names (mechanism 3). The script ran without error,
but this environment withholds all tool output except /evaluate.py results, so
the statistics could not be inspected. The check is therefore **inconclusive
here**; the interpretation above rests on the ex-ante mechanisms and the
negative IC, not on verified extreme-decile characteristics.

## Limitations
- Single specification (20-day CV of `amount`); no robustness across windows
  (10d/60d) or alternative proxies (Amihud ratio volatility, turnover CV).
- CV is sensitive to single-day block-trade spikes in `amount`.
- Panel is CSI500 members only, 2022–2023; the 2023 IC (−0.005) is far weaker
  than 2022 (−0.045), suggesting regime dependence.
- Exploratory evidence only — no performance claims; one trial, but the
  specification was chosen before seeing any result.

## Why negative evidence may be valid
A falsified or null result is informative: it eliminates a mechanism (e.g.,
here it weakens the reversal/oversold interpretation) and prevents sign
shopping. Conversely, even a "supported" result from one specification on two
years of one index panel is weak evidence; independent replication across
periods, markets, and proxy variants is required before any economic
conclusion is drawn.
