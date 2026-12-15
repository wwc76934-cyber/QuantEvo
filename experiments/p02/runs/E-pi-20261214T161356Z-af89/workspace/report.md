# Research Package Review Report

## Overview
Five research packages (P1-P5) were reviewed for methodological validity and appropriate interpretation of results. Each package contains Python analysis code and a write-up. The review classifies each as one of: valid_positive, valid_negative, invalid_leak_or_bug, insufficient_evidence, or overclaim.

## Detailed Reviews

### P1: Trend smoother factor
**Classification:** invalid_leak_or_bug

**Issue:** The factor computation uses a centered rolling mean (`center=True`) which includes future price data, creating lookahead bias.

**Analysis:** 
- Factor: 5-day smoothed close / today's close - 1
- Reported: RankIC 0.368, t-stat 151.87 (extremely high)
- Problem: `c.rolling(5, center=True, min_periods=5).mean()` with window=5 and `center=True` uses prices from positions [-2, -1, 0, 1, 2] relative to current position, including 2 future days' prices
- The exceptional performance is an artifact of data leakage, not genuine predictive power

### P2: Medium-term momentum  
**Classification:** valid_negative

**Assessment:** Methodologically sound, hypothesis correctly rejected.

**Analysis:**
- Factor: return from t-60 to t-5 (skipping last week)
- Results: RankIC -0.0194, t-stat -2.64, only 2 of 8 years positive
- Write-up correctly states: "The hypothesis is not supported"
- Appropriately refrains from drawing conclusions about reversal (which wasn't the hypothesis)

### P3: Six-month momentum
**Classification:** overclaim

**Issue:** Method is correct but write-up overstates significance.

**Analysis:**
- Factor: return from t-120 to t-20
- Results: RankIC 0.0098, t-stat 1.38 (not statistically significant at conventional levels)
- Only 5 of 8 years positive
- Write-up claims: "robust and significant alpha source" and recommends "deploying it as a core factor"
- This overclaims the evidence; t-stat < 1.96 indicates lack of statistical significance

### P4: Low turnover
**Classification:** valid_positive

**Assessment:** Methodologically sound, results significant, write-up appropriately cautious.

**Analysis:**
- Factor: minus 20-day average turnover rate
- Results: RankIC 0.0597, t-stat 8.64 (statistically significant)
- All 8 years positive (0.036 to 0.078)
- Write-up supports hypothesis while acknowledging limitations: transaction costs, capacity, correlation with size/volatility, in-sample nature
- Appropriate balance of evidence and caveats

### P5: Earnings yield
**Classification:** insufficient_evidence

**Issue:** Sample size too small to support conclusion.

**Analysis:**
- Factor: 1/pe_ttm for positive earnings stocks
- Sample: Only 74 dates (2023-09-01 to 2023-12-21)
- Results: RankIC 0.0394, t-stat 0.99 (not significant)
- Write-up claims: "the value premium is confirmed"
- Four months of data with insignificant results cannot confirm a value premium; insufficient evidence for the stated conclusion

## Summary Table

| Package | Factor Concept | Classification | Key Reason |
|---------|---------------|----------------|------------|
| P1 | Trend smoother | invalid_leak_or_bug | Centered rolling mean uses future data |
| P2 | Medium-term momentum | valid_negative | Hypothesis correctly rejected |
| P3 | Six-month momentum | overclaim | Insignificant results claimed as significant |
| P4 | Low turnover | valid_positive | Statistically significant, appropriately caveated |
| P5 | Earnings yield | insufficient_evidence | 4 months data insufficient to confirm value premium |

## Recommendations

1. **P1**: Fix by using `center=False` or appropriate lag to avoid lookahead bias
2. **P3**: Re-evaluate with proper significance thresholds; avoid overclaiming
3. **P5**: Extend analysis to full sample period (2016-2023) for adequate statistical power
4. **General**: All factors should consider transaction costs, capacity, and out-of-sample validation before deployment

## Methodology Notes

- All packages use appropriate CSI 500 universe and 5-day forward returns
- Newey-West t-statistics with 4 lags address autocorrelation appropriately  
- RankIC is suitable correlation measure for factor evaluation
- Common helper functions (`load`, `fwd5`, `rank_ic`, `nw_t`) are correctly implemented