# Report: Short-term / Medium-term Volatility Ratio vs 5-day Forward Returns

## Factor definition
- Daily log returns of `hfq_close`: `r_t = ln(close_t / close_{t-1})`.
- `std5` = 5-session trailing population std of `r` (ddof=0, `min_periods=5`).
- `std20` = 20-session trailing population std of `r` (ddof=0, `min_periods=20`).
- Factor = `std5 / std20` (>1 means short-term vol has expanded relative to the medium-term baseline). Full windows required for both; gaps left NaN, no imputation. `inf` from a degenerate zero `std20` mapped to NaN.
- Assigned direction: **-1** (higher ratio predicts lower 5-day forward returns).

## Evaluation setup
- Panel: member-only CSI500, `/data/panel.parquet`, 2022–2023, 484 dates x 729 instruments; inactive observations NaN; tradable coverage after 65-day warmup 98.03%.
- Forward return: `open(t+6)/open(t+1) - 1`; paired daily cross-sectional ranks (RankIC).
- Newey-West t with lag 10; two-sided normal p.

## Results (1 archived run: exp-001-bea62b58)
| Statistic | Value |
|---|---|
| Days | 458 |
| Mean daily RankIC | **-0.01654** |
| Newey-West t10 | **-1.8771** |
| p (two-sided) | **0.0605** |
| Annual mean IC | 2022: -0.0304, 2023: -0.0035 |

Supporting diagnostics: Q5-Q1 spread -0.00168; high-vol-day mean IC -0.0265 vs low-vol-day -0.0065; baseline rank correlations vol10 +0.239, ret5 +0.209, amount12 +0.300 (factor partially proxies for short-term reversal/vol exposure).

## Verdict: `insufficient`
Applied mechanically: days=458 >= 100 ✓ and |mean|=0.01654 >= 0.01 ✓ and sign(mean)=-1 matches assigned direction -1 ✓, **but p=0.0605 > 0.05** (equivalently |t10|=1.88 < 1.96). The directional verdict requires all three gates simultaneously, so the verdict is `insufficient`, not `supports`. Direction was fixed in advance (-1) and was not flipped after seeing results.

## Why this negative (non-confirming) evidence may be valid
- The point estimate is in the hypothesized direction with a non-trivial magnitude, but the Newey-West standard error (accounting for autocorrelation of the daily IC series) leaves it just short of conventional significance. A p of 0.061 is genuinely ambiguous: under a strict pre-registered threshold it fails, and treating it as a win would be threshold-shopping.
- The evidence is heterogeneous across time: 2022 mean IC -0.0304 (strongly negative) vs 2023 -0.0035 (near zero). The effect, if any, concentrates in the higher-volatility 2022 regime (high-vol-day IC -0.0265), suggesting regime dependence rather than a stable structural relationship.
- Baseline correlations show the ratio overlaps with known short-horizon effects (recent return, short-window vol, amount). Part of the signal may be redundant with these, and a single univariate test cannot separate incremental predictive content.
- With only 458 daily observations over two years and one market regime pair, power is limited; failing to clear p<=0.05 is absence of confirmatory evidence, not proof of absence.

## Limitations
- Exploratory evidence only; no performance claims. Single specification, single horizon, no multiple-testing correction beyond the pre-set gates; the marginal p-value is especially sensitive to the Newey-West lag choice.
- 2023 contributes almost nothing to the effect; a longer or multi-regime sample would be needed for a robust conclusion.
- `inf`-to-NaN handling for zero `std20` cells is a minor definitional choice (nan rate 6.18% overall, largely warmup-driven).
