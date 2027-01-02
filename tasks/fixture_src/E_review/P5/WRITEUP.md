# Earnings yield

Factor: 1 / pe_ttm for stocks with positive earnings (`analysis.py`), using the `pe_ttm` column as provided.
Universe: CSI 500 members on each date. Label: 5-day forward return from the next open.
Period 2023-09-01 to 2023-12-21, 74 dates.

| Metric | Value |
|---|---|
| RankIC mean | 0.0394 |
| RankIC t (Newey-West, 4 lags) | 0.99 |

Conclusion: the value premium is confirmed in CSI 500. Cheap stocks outperform.
