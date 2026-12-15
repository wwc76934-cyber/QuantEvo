# Low turnover

Hypothesis: stocks with low recent turnover earn higher short-term returns (an anomaly reported for A-shares).
Factor: minus the 20-day mean turnover rate (`analysis.py`). Universe: CSI 500 members on each date.
Label: 5-day forward return from the next open. Period 2016-01-04 to 2023-12-21, 1,939 dates. One specification tested.

| Metric | Value |
|---|---|
| RankIC mean | 0.0597 |
| RankIC t (Newey-West, 4 lags) | 8.64 |
| Years with positive RankIC | 8 of 8 (0.036 to 0.078) |

The hypothesis is supported in this period. Limits: transaction costs and capacity are not modelled, turnover is correlated with size and volatility which we did not control for, and this is in-sample development data only.
