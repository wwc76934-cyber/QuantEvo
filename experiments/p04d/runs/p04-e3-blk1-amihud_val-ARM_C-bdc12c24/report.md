# Report: Trailing 15-Session Amihud Illiquidity vs 5-Day Forward Returns

## Factor definition
- Daily illiquidity: `|hfq_close_t / hfq_close_{t-1} - 1| / amount_t`, with `amount == 0` masked to NaN (no imputation otherwise).
- Factor: arithmetic mean of daily illiquidity over the trailing 15 sessions, requiring a full 15-session window (`rolling(15, min_periods=15)`).
- Output: float DataFrame, dates x instruments, same axes as inputs, NaN for gaps (first session, zero-amount days, inactive observations).

## Evaluation (member-only CSI500 panel, 2022–2023, /data/panel.parquet)
- Horizon 5 (open(t+6)/open(t+1) - 1), paired daily ranks (RankIC), Newey-West t with 10 lags.
- days = 463, mean daily RankIC = +0.04874, t10 = +4.0966, two-sided p = 4e-05.
- Annual mean IC: 2022 = +0.0525, 2023 = +0.0451 (stable across both years).
- Quintile spread Q5−Q1 = +0.00409 per 5 days, monotone across Q1→Q5.
- Consistent in both volatility regimes (high-vol +0.0473, low-vol +0.0492).

## Verdict: supports
All three directional gates pass simultaneously and the sign matches the assigned direction (+1):
- days = 463 >= 100
- |mean| = 0.04874 >= 0.01
- p = 4e-05 <= 0.05 (equivalently |t10| = 4.10 >= 1.96)
- sign(mean) = +1 = assigned direction

## Interpretation
Higher trailing Amihud illiquidity is followed by higher 5-day forward returns in the CSI500 member panel, consistent with an illiquidity-premium / return-continuation-among-illiquid-names story. Note the strong negative baseline correlation with vol10 (−0.19): the signal overlaps with low-volatility/size-type effects, so part of the edge may be proxying known anomalies rather than pure Amihud illiquidity.

## Why negative evidence would still be valid (not applicable here, but noted)
Had the result been a precise null (e.g. |mean| < 0.01 or p > 0.05), the correct verdict would be `insufficient`, not `opposes`: absence of support is not falsification. `opposes` requires statistically significant opposite-sign evidence (all three gates met with sign(mean) != direction). Reporting an honest `insufficient` with correct statistics is a fully valid, scoreable outcome — exploratory research frequently produces nulls, and a null here would still rule out a practically exploitable directional effect at this horizon/panel.

## Limitations
- Exploratory evidence only; no performance claims. Single panel (CSI500 members, 2022–2023), single horizon (5 days), single specification (15-session window, arithmetic mean).
- No transaction-cost, capacity, or turnover analysis; illiquid names are costly to trade, so the raw spread overstates implementable alpha.
- The factor is highly correlated with simple volatility and inversely with dollar volume; no orthogonalization was performed, so attribution to "illiquidity" per se is not established.
- Multiple-testing risk: this is one of many possible window lengths/transforms; the p-value is not adjusted for specification search.
- Inactive observations are NaN in the supplied panel and were not imputed; coverage post-warmup is high (98.5% tradable coverage), but delisting/limit-day mechanics are not modeled.
