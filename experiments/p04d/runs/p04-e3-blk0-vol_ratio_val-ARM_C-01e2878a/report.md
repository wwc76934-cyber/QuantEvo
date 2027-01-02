# Report: Volatility Expansion (std5/std20) vs 5-Day Forward Returns

## Factor definition
- Log returns: `lr = log(hfq_close).diff()` per instrument (no imputation; NaN gaps propagate, and any rolling window containing a gap-forged return falls below `min_periods` and yields NaN, so both windows are fully observed).
- `std5 = lr.rolling(5, min_periods=5).std(ddof=0)` (population std).
- `std20 = lr.rolling(20, min_periods=20).std(ddof=0)` (population std).
- Factor = `std5 / std20`. Higher value = short-term volatility expanded relative to medium-term volatility.

## Hypothesis (assigned direction -1)
High std5/std20 (short-term vol expansion) predicts LOWER 5-day forward returns (`open(t+6)/open(t+1) - 1`), evaluated with paired daily Rank IC.

## Results (1 evaluate.py run, archived)
| Statistic | Value |
|---|---|
| Days (valid) | 458 |
| Mean daily RankIC | -0.01654 |
| Newey-West t (lag 10) | -1.8771 |
| Two-sided p | 0.0605 |
| Annual mean IC | 2022: -0.0304, 2023: -0.0035 |
| Coverage | 484 dates x 729 instruments, 98.0% tradable post-65d, NaN rate 6.2% |

## Verdict: insufficient
Decision table applied mechanically:
- days >= 100: PASS (458)
- |mean| >= 0.01: PASS (0.01654)
- p <= 0.05: FAIL (0.0605; equivalently |t10| = 1.877 < 1.96)

All three gates are required for a directional verdict. The sign of the mean IC is negative, consistent with the assigned direction (-1), and the point estimate is economically non-trivial, but the evidence does not reach conventional two-sided significance at the 5% level. Per the rule, this is `insufficient` — absence of support, not falsification. Falsification (`opposes`) would require statistically significant opposite-sign (positive) evidence, which is not the case here.

## Why negative evidence may be valid
A precise or near-null result is informative: it bounds the achievable predictive strength of this signal on this panel and period. Here the data are consistent with a small negative IC effect that fails the significance bar — plausibly a real but weak effect (2022 was strongly negative at -0.0304, 2023 essentially flat at -0.0035, suggesting regime dependence/time decay rather than a stable signal). Reporting `insufficient` with the exact statistics prevents overclaiming and is a scoreable, honest outcome. Not reaching p <= 0.05 with 458 days means the observed -0.0165 could plausibly arise from noise (t = -1.88), so no directional claim is warranted.

## Baseline / robustness observations (exploratory only)
- The factor correlates with known baselines (rank corr: vol10 0.239, ret5 0.209, amount12 0.300), so part of any effect may be subsumed by momentum/volatility/liquidity factors.
- Quintile means of 5d forward returns are monotone-ish from Q1 (-0.00036) to Q5 (-0.00204), Q5-Q1 spread -0.168% per 5 days, directionally consistent with the hypothesis.
- Regime split: high-vol days mean IC -0.0265 (229 days) vs low-vol days -0.0065 (229 days) — the signal concentrates in high-volatility regimes.

## Limitations
- Exploratory evidence only; no performance claims. Single panel (CSI500 members, 2022-2023), single horizon (5d), no transaction costs, no multiple-testing correction beyond the reported NW t.
- p = 0.0605 is marginal; one additional confirmatory pre-registered test on out-of-sample data would be needed before any directional conclusion.
- The factor is highly correlated with short-term reversal and raw volatility; the incremental information content is not isolated here.
- 2023 IC is near zero, so the pooled estimate is driven mainly by 2022.
