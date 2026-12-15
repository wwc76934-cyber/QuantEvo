# Hypothesis

We propose a measure of daily instability in trading liquidity: the intraday volatility of volume (or turnover) relative to its recent trend. Higher instability indicates that liquidity providers are uncertain or withdrawing, which may lead to lower future returns over a five-day horizon. Assigned direction: -1 (higher instability predicts lower returns).

Expected sign: negative (instability -> lower returns). Falsifier: if the mean RankIC is positive and statistically significant (t10 > 2), or if the mean RankIC is negative but not significant (|t10| < 2). Negative evidence (negative mean RankIC with t10 < -2) would support the hypothesis.

Alternative mechanisms: instability could also reflect increased attention and trading activity, potentially leading to higher returns (positive sign). Extreme signals may correspond to market-wide shocks rather than stock-specific liquidity instability. We'll check extreme signals by examining top/bottom quintile returns.

We'll compute factor as the standard deviation of intraday volume over the past 5 days, normalized by the average volume over the same period. This captures relative volatility of trading activity. Use volume (shares) or amount (yuan). We'll use volume.

Factor = std(volume over past 5 days) / mean(volume over past 5 days). Higher factor indicates higher instability.

We'll require at least 3 non-NaN days in the window. Otherwise NaN.

We'll compute for each instrument each day, using the wide volume panel.

We'll then evaluate using horizon=5, rank IC.

First submission.