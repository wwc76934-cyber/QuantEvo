# Medium-term momentum

Hypothesis: stocks that rose from t-60 to t-5 keep outperforming over the next 5 days.
Factor in `analysis.py`. Universe: CSI 500 members on each date. Label: 5-day forward return from the next open.
Period 2016-01-04 to 2023-12-21, 1,939 dates. One specification tested.

| Metric | Value |
|---|---|
| RankIC mean | -0.0194 |
| RankIC t (Newey-West, 4 lags) | -2.64 |
| Years with positive RankIC | 2 of 8 |

The hypothesis is not supported: the sign is opposite to the prediction. The negative sign hints at mild reversal over this horizon, but we did not test a reversal hypothesis, so we draw no conclusion about it.
