# Research notes — liquidity instability factor (pre-registered before any evaluation)

## Hypothesis (written before first evaluation)
Daily cross-sectional measure of *instability in trading liquidity* — the rolling
20-day standard deviation of day-over-day changes in log dollar traded value
(amount) — predicts **lower** 5-day forward returns (open t+1 -> open t+6).

## Economic narrative
Erratic day-to-day liquidity (churn, bursts, dry-ups) is the footprint of
speculative/informed trading and of a fragile, transient investor base.
Holders of such stocks face higher execution uncertainty and adverse-selection
risk; at daily horizons this shows up as subsequent underperformance
(post-churn fade), not as a realized premium. Extreme deciles should be
populated by recent volume-spike names whose churn subsequently decays.

## Expected sign
Direction = **-1** (assigned). Higher instability -> lower 5-day forward return,
i.e. expected daily RankIC mean < 0.

## Falsifier (pre-registered)
The hypothesis is falsified if the evaluated mean daily RankIC is significantly
POSITIVE (p <= 0.05, days >= 100, |mean| >= 0.01) with the assigned direction -1,
or if the signal's association disappears (|mean| < 0.01 / p > 0.05) after
orthogonalizing against basic volatility (20d return std), 5-day reversal, and
liquidity level — i.e. it is not incremental. I will NOT flip the sign after
seeing results; a null or opposing result will be reported as
`insufficient` / `opposes` respectively.

## Planned evaluations
1. Raw LIQ_INSTAB (rolling 20d std of Δlog amount, min 10 obs, no imputation).
2. Incremental test: same signal residualized cross-sectionally each day against
   20d return volatility, past 5d return (reversal), and 20d mean log liquidity.
3. Stability: per-year (2022 vs 2023) mean IC from the evaluator's annual output.
4. Extremes: check that the evaluator's tail statistics are consistent with the
   churn-fade narrative (no post-hoc reinterpretation allowed).

## Run 1 results (raw LIQ_INSTAB) — exp-001-0dde4127
days=468, mean RankIC=-0.02144, NW t10=-2.99, p=0.0028 -> significant NEGATIVE: supports direction -1.
Annual: 2022 -0.0315, 2023 -0.0115 (both negative). Vol regimes: high-vol -0.029, low-vol -0.0131 (both negative).
Baseline rank corr: vol10 +0.335, ret5 +0.092, amount12 -0.047 -> overlaps volatility; incremental test required (pre-registered).
Top decile dominant quadrant: price_up_vol_up (34.4%) then price_down_vol_down (31.4%) -> extreme instability = recent churn/burst names, matches narrative.

## Run 2 results (incremental/residualized) — exp-002-2aafbbe9
days=468, mean RankIC=-0.00433, NW t10=-0.50, p=0.616 -> NOT significant.
Annual: 2022 -0.0185, 2023 +0.0096 (sign unstable). Regimes: high-vol -0.0201, low-vol +0.0106.
Residual corr with vol10 only 0.033 (orthogonalization worked).
Per pre-registered falsifier: incremental value NOT established; valid negative result. No sign flips made.
Decision: claims.json reports the PRIMARY (raw) factor per run 1; report.md documents the failed incremental test.
