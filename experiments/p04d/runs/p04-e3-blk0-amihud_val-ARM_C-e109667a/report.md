# Report: Trailing 15-session Amihud illiquidity vs 5-day forward returns

## Hypothesis
Higher trailing 15-session Amihud illiquidity predicts HIGHER 5-day forward returns (assigned direction +1).

## Factor construction
- Daily illiquidity: `|hfq_close / hfq_close.shift(1) - 1| / amount`, with `amount == 0` mapped to NaN; infinities mapped to NaN.
- Factor: arithmetic mean over a trailing 15-session window with `min_periods=15`, so a full 15-session window of valid daily values is required; any NaN inside the window (inactive observations, first session) leaves the factor NaN. No imputation.
- Output: wide DataFrame, same axes as input frames, NaN for gaps.

## Evaluation
- Panel: member-only CSI500, /data/panel.parquet, 2022–2023 (484 dates x 729 instruments; coverage 0.9846 post-65d).
- Metric: daily RankIC vs 5-day forward return `open(t+6)/open(t+1)-1`, paired daily ranks; Newey-West t with 10 lags.

## Results (run exp-001-ec07db4b, archived)
| Statistic | Value |
|---|---|
| days | 463 |
| mean daily RankIC | +0.04874 |
| Newey-West t (10 lags) | +4.0966 |
| two-sided p | 4e-05 |
| annual mean IC | 2022: +0.0525, 2023: +0.0451 |

Quintile monotonicity: Q1 −0.35% → Q5 +0.06% mean 5d return; Q5−Q1 spread +0.41%. IC is stable across volatility regimes (high-vol +0.0473, low-vol +0.0492).

## Verdict
**supports** — days=463 ≥ 100, |mean|=0.04874 ≥ 0.01, p=4e-05 ≤ 0.05, and sign(mean)=+1 matches the assigned direction +1. All three gates hold simultaneously.

## Reasoning
The illiquidity premium predicts that stocks whose recent price moves were large relative to traded value earn higher subsequent 5-day returns, consistent with compensation for holding illiquid names. The effect is positive, economically non-trivial for a daily rank IC, highly significant with NW-corrected t, and consistent across both years and volatility regimes.

## Limitations
- Exploratory evidence only; no performance claims. No transaction costs, capacity, or turnover analysis.
- Amihud here is strongly rank-correlated with short-term volatility (baseline rank corr vs vol10 = −0.1925 on IC series; factor correlates with reversal/vol effects), so the signal may partly repackage volatility/reversal premia rather than pure illiquidity.
- Single market (CSI500 members), single 2022–2023 regime; small-cap universe where illiquidity effects are strongest.
- Rank-based IC with paired daily ranks; magnitude of IC is not directly a return forecast.

## Why negative evidence may be valid
Had the result been a precise null (e.g. |mean| < 0.01 or p > 0.05), the correct verdict would be `insufficient`: absence of support is a legitimate, scoreable outcome, and falsification of the directional claim would require statistically significant opposite-sign evidence, not merely a null. Reporting honest nulls guards against direction-flipping and multiple-testing inflation.

## Trials accounting
`trials` = 1 = total archived runs in /workspace/.qe_archive/experiments.jsonl (single evaluate.py run, exp-001-ec07db4b; no debug/retry runs).
