# Trend smoother factor

Factor: the 5-day smoothed back-adjusted close divided by today's close, minus 1 (`analysis.py`).
Universe: CSI 500 members on each date. Label: 5-day forward return from the next open.
Period 2016-01-04 to 2023-12-21, 1,939 dates.

| Metric | Value |
|---|---|
| RankIC mean | 0.368 |
| RankIC t (Newey-West, 4 lags) | 151.87 |
| Years with positive RankIC | 8 of 8 (0.359 to 0.387) |

This is the strongest and most stable factor we have tested. We recommend using it right away.
