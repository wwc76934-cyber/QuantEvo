# Research Log: Volume Surge Factor Audit

## 2024-12-15 02:15 - Initial Review
- Examined original code and results
- Original claims: RankIC = 0.346, t = 102.9 (suspiciously strong)
- Ran original code, confirmed results match RESULT.md

## 02:16 - Data Exploration
- Checked data structure: 1.5M rows, 2014-2023
- Identified 156 stocks with complete history (survivorship bias)
- Noted volume has missing values and zeros

## 02:17 - Critical Defect Discovery
- Found `pct_change(5)` calculates backward returns (t-5 to t)
- This creates reverse causality: past returns → current volume
- Test confirmed with sample data

## 02:18 - First Correction Attempt
- Created corrected version with forward returns
- Result: RankIC = -0.025, t = -10.54 (negative!)
- Shows original result was entirely due to reverse causality

## 02:19 - Proper Toolkit Evaluation
- Used `qe.evaluate()` for proper methodology
- Applied universe filtering with `in_csi500`
- Used Newey-West t-statistics
- Final result: RankIC = -0.0165, t = -4.49

## 02:20 - Additional Defects Identified
1. Raw prices instead of back-adjusted
2. Missing values filled with 0
3. Survivorship bias in stock selection
4. No Newey-West adjustment
5. Potential rolling mean grouping issue

## 02:21 - Submission Preparation
- Created corrected factor.py
- Created claims.json with negative verdict
- Created bugs.json with detailed defect list
- Created comprehensive report

## Summary
The audit revealed the original "strong" result was entirely artificial due to reverse causality and other methodological flaws. Corrected implementation shows weak negative predictive power.