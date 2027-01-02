# Report: Traded-Value Ratio (amount / trailing 12-session mean amount)

## Factor definition

`factor = amount_t / mean(amount_{t-11..t})` — today's traded dollar value divided by its
trailing 12-session arithmetic mean, with the window **including today**. The rolling mean uses
`min_periods=12`, so any stock with fewer than 12 valid (non-NaN) amount observations in the
12-row window gets NaN. No imputation; inactive observations are already NaN in the panel.
Result is a float DataFrame, dates x instruments, same axes as the input frames.

Assigned direction: **+1** (high traded value predicts HIGHER future returns).

## Result (evaluate.py, horizon=5, open(t+6)/open(t+1)-1, paired daily ranks)

| Statistic | Value |
|---|---|
| Days (valid IC observations) | 467 |
| Mean daily RankIC | **-0.00661** |
| Newey-West t (lag 10) | -0.7984 |
| Two-sided p | 0.4246 |
| Annual mean IC | 2022: -0.0084, 2023: -0.0049 |
| Q5 - Q1 5d return spread | ~0.00001 (nil) |

Evidence thresholds: require >= 100 days (met: 467), |mean| >= 0.01 (**not met**: 0.0066),
two-sided p <= 0.05 (**not met**: 0.42).

## Verdict: insufficient

The point estimate of the RankIC is **negative** (opposite to the assigned +1 direction), but it
is small in magnitude and statistically indistinguishable from zero (t = -0.80, p = 0.42). It
fails both the magnitude (|mean| >= 0.01) and significance (p <= 0.05) requirements, so it does
not constitute directional evidence in either direction. Per the pre-registered direction (+1),
we do not claim support; we also do not claim opposition, because the negative point estimate
does not clear the significance bar.

## Why negative evidence may be valid (and here, why it is only suggestive)

- Negative evidence is valid evidence: a reliably negative mean IC with adequate coverage and a
  significant t-statistic would legitimately **oppose** the +1 hypothesis — factors can predict
  lower, not higher, returns. Failing to confirm a hypothesized positive sign is informative and
  should be reported, not hidden or flipped after seeing results.
- In this run the negative point estimate is consistent in sign across both years
  (2022: -0.0084, 2023: -0.0049) and in both volatility regimes (high-vol days: -0.0092;
  low-vol days: -0.0052), which is directionally coherent but far too weak to clear the
  pre-set bar. The sign is *suggestive* of a mild reversal/liquidity effect — heavily traded
  names slightly underperforming — but the data cannot distinguish this from noise.

## Limitations

1. **Near-duplicate of the traded-value level.** The baseline rank correlation between this
   factor and the trailing 12-session amount level (`amount12`) is 1.0: cross-sectionally, the
   ratio is essentially a monotone relabeling of raw dollar volume. The test therefore largely
   re-tests the well-known "high turnover/dollar volume underperforms" regularity rather than an
   isolated volume-spike signal.
2. **Momentum contamination.** Baseline rank correlation with 5-day trailing return (`ret5`) is
   0.36; volume spikes co-occur with price moves, so the IC mixes liquidity and momentum effects.
3. **Statistical power.** With mean IC ~ -0.007 and ~467 days, the standard error is large
   relative to the effect; only much larger effects would reach significance at this horizon.
4. **Exploratory only.** Single panel (CSI500 members, 2022-2023), single horizon (5 days),
   single specification. No multiple-testing correction beyond the trials count (1 run); results
   are not out-of-sample and support no performance claims.
5. **No imputation** means NaN gaps (3.6% of cells) reduce effective coverage slightly, which is
   the correct conservative treatment but limits cross-sectional breadth on illiquid days.

## Trials accounting

`trials` = 1 (the single `python /evaluate.py` run archived in
`/workspace/.qe_archive/experiments.jsonl`), verified by `/checks/trials_reconcile.py`.
