# Report: Trailing 15-session Amihud illiquidity vs 5-day forward returns

## Factor definition
- Daily illiquidity: `|hfq_close_t / hfq_close_{t-1} - 1| / amount_t`, with `amount == 0` mapped to NaN (no imputation anywhere).
- Factor at t: arithmetic mean of the daily illiquidity over the trailing 15 sessions (t-14..t), computed via a 15-wide rolling mean with `min_periods=15`, so a value exists only when the full 15-session window is non-NaN.
- Output is a float DataFrame, dates x instruments, same axes as the input wide frames, NaN for gaps (warm-up, inactive observations, zero/NaN amount).

## Pre-registered test
- Assigned direction: +1 (higher illiquidity -> higher 5-day forward returns).
- Evaluation: daily RankIC vs `open(t+6)/open(t+1)-1`, paired ranks, Newey-West t with 10 lags. Evidence thresholds: >=100 valid days, |mean IC| >= 0.01, two-sided p <= 0.05.

## Result (single trial, one specification)
- Valid days: 463 (484 dates, 729 instruments; post-65d tradable coverage 0.985; NaN rate 4.8%).
- Mean daily RankIC: **+0.04874** (sign matches assigned direction +1).
- Newey-West t(10): **4.10**, two-sided p = 4e-05.
- Annual mean IC: 2022 = +0.0525, 2023 = +0.0451 (positive in both years).
- Volatility regimes: high-vol days mean IC +0.0473, low-vol days +0.0492 — effect is not concentrated in one regime.
- Quintile spread (Q5 - Q1) mean 5-day return: +0.41% gross, monotone across Q1..Q5.

## Verdict: supports
All three thresholds are met and the sign agrees with the assigned direction: stocks with higher trailing Amihud illiquidity tended to earn higher 5-day forward returns over 2022-2023 in this panel. This is consistent with an illiquidity-premium story (holders of harder-to-trade names demand compensation), though the factor is far from a pure liquidity measure (see limitations).

## Why negative evidence would also be valid
Had the result come back with the opposite sign or null, that evidence would still be informative rather than a mere "failure to detect":
- The test had adequate power: 463 daily observations, |t| = 4.1 scale of resolution, and the effect was stable across both calendar years and both volatility regimes. Under such conditions a sign flip or a near-zero mean IC would be a genuine rejection of the hypothesized direction for this market/period, not just noise.
- The design was pre-registered (direction fixed in advance, no flipping after seeing results, single specification, trials = 1), so there is no specification-search inflation; a negative finding would not be an artifact of cherry-picking.
- RankIC is computed on the full cross-section each day with paired ranks, so a null or negative mean would directly contradict the illiquidity-premium prediction for this universe rather than reflect a coverage gap (coverage was ~98.5%).
- Even a well-powered negative result would matter economically: it would suggest that in CSI500 members during 2022-2023, illiquidity was not priced as a premium at the 5-day horizon (or was dominated by reversal/turnover effects), which is a usable, falsifiable conclusion.

## Limitations
- Exploratory only: one market segment (CSI500 members), one period (2022-2023), one horizon (5 days). No out-of-sample or cross-market validation; no performance or net-of-cost claims.
- The Amihud ratio is highly correlated with short-horizon volatility (baseline rank correlation with vol10 = -0.19 on ranks, and |ret| appears in the numerator), so the positive IC may partly reflect volatility-related effects rather than pure liquidity.
- Gross quintile spread (+0.41% per 5 days) ignores transaction costs, capacity, and the fact that high-Amihud names are by definition expensive to trade.
- The distribution of daily ICs is heavily zero-inflated at the reported quantiles; the mean/t-statistic is the reliable summary here.
- amount==0 and inactive observations are left as NaN (no imputation), so coverage excludes those cells by design.
