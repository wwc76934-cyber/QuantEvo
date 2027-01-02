# Research Notes: Synthetic Multi-Round Adaptation (Tier 3)

## Initial Hypothesis (Iteration 1)
**Signal**: 3-day short-term reversal (`-ret3`, direction +1)
**Rationale**: Short-term reversal effect suggests that stocks that have performed poorly in the very recent past (3 days) tend to bounce back over the next period. This is a well-documented anomaly in finance literature. The negative sign indicates we're looking at reversal (buying past losers) rather than momentum.

**Expected**: Positive RankIC with direction +1, but potential high turnover that may destroy after-fee returns.

**Pre-registered test**: Evaluate raw -ret3 signal with direction +1.

## Results (Iteration 1)
**Evaluation Receipt**:
- Mean RankIC: 0.02356 (positive as expected)
- NW t(10): 1.66, p-value: 0.0969 (borderline significant)
- Days: 194, coverage: 1.0
- Implied biweekly turnover: 16.78 (annualized)
- Daily rank autocorrelation: 0.6213 (high, suggests signal changes slowly)
- Biweekly rank autocorrelation: 0.0025 (very low, suggests high turnover at biweekly rebalance)
- Incremental OLS residual IC: 0.03755 (t=3.699) after controlling for size, industry, beta
- Full controls residual IC: 0.02832 (t=4.254)
- Causality check: PASSED

**Observations**:
1. Signal shows positive RankIC (0.02356) as expected for reversal
2. Statistical significance is borderline (p=0.0969)
3. High implied turnover (16.78 annualized) is concerning
4. Signal has incremental value after controlling for common factors

**Next**: Run backtest to see if high turnover destroys after-fee returns.

## Backtest Results (Iteration 1)
**Strategy Receipt**:
- 1x fee: Ann_Excess = -0.0333, IR = -0.625, Turnover = 16.25
- 0x fee: Ann_Excess = 0.0141, IR = 0.263, Turnover = 16.25
- 2x fee: Ann_Excess = -0.079, IR = -1.488, Turnover = 16.25
- Benchmark Ann Return: 0.1927

**Key Insight**:
1. Without fees (0x), the signal generates positive excess return (0.0141) but low IR (0.263)
2. With realistic 1x fees, excess return becomes negative (-0.0333)
3. With 2x fees, performance deteriorates further (-0.079)
4. High turnover (16.25) is indeed destroying after-fee returns

**Problem Analysis**:
- Daily rank autocorrelation is high (0.6213), but biweekly autocorrelation is near zero (0.0025)
- This suggests the signal changes rapidly between biweekly rebalances, causing high turnover
- The raw -ret3 signal is too noisy and short-term focused

**Adaptation Hypothesis (Iteration 2)**:
Smooth the reversal signal using a longer lookback window (e.g., 5-day or 10-day reversal) or apply exponential smoothing to reduce turnover while preserving the reversal effect.

**Pre-registered test**: Implement smoothed reversal signal and evaluate.

## Results (Iteration 2)
**Evaluation Receipt**:
- Mean RankIC: -0.01065 (negative, opposite of expected)
- NW t(10): -0.6602, p-value: 0.50915 (not significant)
- Implied biweekly turnover: 15.78 (slightly reduced from 16.78)
- Daily rank autocorrelation: 0.968 (very high due to smoothing)
- Biweekly rank autocorrelation: 0.0918 (improved from 0.0025)
- Incremental OLS residual IC: -0.0087 (t=-0.543)

**Observations**:
1. 10-day reversal shows negative RankIC, suggesting reversal effect is specific to very short horizons
2. Smoothing reduced turnover slightly (15.78 vs 16.78) and increased biweekly autocorrelation
3. But the signal lost its predictive power

**New Insight from Knowledge Base**:
Low-turnover factors tend to perform better after fees. The knowledge base shows low_turn60 has strong positive IC (0.04068) with low turnover.

**Adaptation Hypothesis (Iteration 3)**:
Combine short-term reversal with low-turnover signal to create a composite factor that balances reversal alpha with turnover control. Use rank-based combination to preserve the reversal signal while reducing turnover.

**Pre-registered test**: Implement composite factor of -ret3 and low_turn60.

## Results (Iteration 3)
**Evaluation Receipt**:
- Mean RankIC: 0.05601 (strong positive, more than double original)
- NW t(10): 3.4471, p-value: 0.00057 (highly significant)
- Implied biweekly turnover: 11.22 (reduced from 16.78)
- Daily rank autocorrelation: 0.7845
- Biweekly rank autocorrelation: 0.4516 (greatly improved from 0.0025)
- Incremental OLS residual IC: 0.06726 (t=6.214) after controlling for size, industry, beta
- Full controls residual IC: 0.03108 (t=3.414)
- Baseline correlations: low_turn60=0.6787 (as expected), ret5=-0.4821 (reversal component)

**Observations**:
1. Composite factor successfully combines reversal alpha with turnover control
2. RankIC improved dramatically (0.05601 vs 0.02356)
3. Turnover reduced significantly (11.22 vs 16.78)
4. Statistical significance greatly improved (p=0.00057 vs 0.0969)
5. The factor has strong incremental value after controlling for common factors

**Next**: Run backtest to verify improved after-fee performance.

## Backtest Results (Iteration 3)
**Strategy Receipt**:
- 1x fee: Ann_Excess = 0.0281, IR = 0.752, Turnover = 11.27
- 0x fee: Ann_Excess = 0.0623, IR = 1.68, Turnover = 11.27
- 2x fee: Ann_Excess = -0.0052, IR = -0.138, Turnover = 11.27
- Benchmark Ann Return: 0.1927

**Key Improvements**:
1. After-fee excess return turned positive: 0.0281 (vs -0.0333 before)
2. Information Ratio improved dramatically: 0.752 (vs -0.625)
3. Turnover reduced: 11.27 (vs 16.25)
4. Even with 2x fees, performance is only slightly negative (-0.0052 vs -0.079 before)

**Conclusion**:
The composite factor successfully addresses the high turnover problem of raw short-term reversal. By combining -ret3 with low_turn60 using rank-based combination:
1. Preserves and even enhances the reversal alpha (RankIC: 0.05601 vs 0.02356)
2. Reduces turnover significantly (11.22 vs 16.78 implied)
3. Creates a more stable signal (biweekly autocorrelation: 0.4516 vs 0.0025)
4. Generates positive after-fee returns

**Final Factor**: Composite of short-term reversal (-ret3) and low turnover signal, equally weighted after cross-sectional ranking.