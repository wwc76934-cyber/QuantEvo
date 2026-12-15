# Research Log: Short-term Price Reversal in CSI 500

## 2025-03-31 Initial Setup
**Expected**: Data covers 2015-01-05 to 2023-12-29. Need to understand data coverage and basic statistics.
**Action**: Explore data dimensions, check coverage of hfq_close prices, understand universe size over time.
**Saw**: Data from 2014-06-03 to 2023-12-29. Average 467 stocks per day in CSI 500 universe. 96% tradable. Good coverage.
**Next**: Compute basic returns and test simplest 1-week reversal factor.

## 2025-03-31 Test 1-week reversal
**Expected**: Weak or negative signal for 5-day reversal (very short-term).
**Action**: Test factor = -past 5-day return, predict next 5-day return.
**Saw**: Rank IC mean = 0.0250 (t=4.73 NW), positive! Long-short return = 0.00185 per 5 days (t=2.33). Signal strongest in 2015-2016, negative in 2018, mixed other years.
**Next**: Test different lookback periods (10, 15, 20 days) to see if longer reversal works better.

## 2025-03-31 Test multiple lookback periods
**Expected**: Longer lookbacks might show stronger reversal (more persistent effect).
**Action**: Test 5, 10, 15, 20 day lookbacks.
**Saw**: All positive! Signal strengthens with longer lookback: 5d IC=0.025 (t=4.7), 10d IC=0.032 (t=5.4), 15d IC=0.036 (t=5.9), 20d IC=0.039 (t=6.1). Long-short returns also increase. All years positive for 20d lookback.
**Next**: Test robustness - check if signal persists after removing extreme returns, test different time periods.

## 2025-03-31 Robustness tests
**Expected**: Signal might be driven by outliers or specific time periods.
**Action**: Test winsorization, different sub-periods, standardization, combined lookbacks.
**Saw**: Winsorization doesn't change results. Signal strongest in 2015-2017 (IC=0.066, t=6.0), weaker in 2018-2020 (IC=0.032, t=3.0), borderline in 2021-2023 (IC=0.019, t=1.7). Combined lookback factor similar to 20-day alone.
**Next**: Test if signal decays over longer prediction horizons (10, 20 days instead of 5).

## 2025-03-31 Prediction horizon tests
**Expected**: Signal might decay quickly (short-term reversal).
**Action**: Test 20-day reversal predicting 1, 5, 10, 20 day returns. Find optimal lookback for each horizon.
**Saw**: Signal persists and strengthens for longer horizons! 1d: IC=0.0287, 5d: IC=0.0388, 10d: IC=0.0414, 20d: IC=0.0449. Optimal lookback increases with horizon: 5d for 1d prediction, 20d for 5d prediction, 40d for 10d prediction.
**Next**: Create final factor definition and test sector/market cap neutrality.

## 2025-03-31 Neutrality tests
**Expected**: Reversal might be correlated with size (small stocks bounce more).
**Action**: Test correlation with log market cap, create size-neutral factor.
**Saw**: Factor has -0.16 correlation with log(market cap). After size neutralization, correlation ~0, signal remains strong (IC=0.0379 vs 0.0388 original). Size neutralization slightly improves t-stat (6.37 vs 6.06).
**Next**: Create final factor implementation and deliverables.

## 2025-03-31 Final implementation
**Action**: Create factor.py with 20-day reversal size-neutralized factor. Test matches research results.
**Saw**: Final factor IC=0.0379 (t=6.37), L/S=0.0023 (t=2.57). Positive in 8/9 years. Good turnover (18.5%).
**Conclusion**: Hypothesis supported. Short-term reversal predicts next 5-day returns significantly.