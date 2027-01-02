# Research Package Review Report

## Summary

Reviewed five research packages (P1-P5) analyzing factors for CSI 500 stocks. Each package was evaluated for methodological correctness and alignment between evidence and claims.

## Detailed Reviews

### P1: Trend Smoother Factor
- **Classification**: `invalid_leak_or_bug`
- **Issue**: The factor uses `rolling(5, center=True, min_periods=5).mean()` which incorporates future prices (t-2 to t+2). This creates lookahead bias.
- **Evidence**: When corrected to `center=False` (using only past data), the RankIC drops from 0.368 to 0.0167 (95% reduction).
- **Conclusion**: The impressive results are artifacts of data leakage, not genuine predictive power.

### P2: Medium-term Momentum  
- **Classification**: `valid_negative`
- **Assessment**: Method correctly computes returns from t-60 to t-5 using only past data.
- **Results**: RankIC -0.0194 (t=-2.64), opposite to hypothesized positive momentum. Only 2 of 8 years positive.
- **Write-up quality**: Correctly states hypothesis not supported and draws no conclusion about the observed reversal pattern.
- **Conclusion**: Proper negative result reporting.

### P3: Six-month Momentum
- **Classification**: `overclaim`
- **Assessment**: Method correctly computes returns from t-120 to t-20.
- **Results**: RankIC 0.0098 (t=1.38), not statistically significant at 5% level (critical t~1.96). Three years (2016, 2021, 2022) show negative RankIC.
- **Write-up issue**: Claims "robust and significant alpha source" and "holds across market regimes" despite weak statistical evidence and mixed yearly performance.
- **Conclusion**: Method is fine but conclusions overstate the evidence.

### P4: Low Turnover
- **Classification**: `valid_positive`
- **Assessment**: Method correctly computes negative 20-day average turnover.
- **Results**: RankIC 0.0597 (t=8.64), positive all 8 years (0.036 to 0.078).
- **Write-up quality**: Acknowledges limitations (transaction costs, correlation with size/volatility, in-sample data).
- **Conclusion**: Solid positive result with appropriate caveats.

### P5: Earnings Yield
- **Classification**: `insufficient_evidence`
- **Assessment**: Method correctly computes 1/PE for stocks with positive earnings.
- **Results**: Based on only 74 trading days (last 4 months of 2023), RankIC 0.0394 (t=0.99), not statistically significant.
- **Write-up issue**: Claims "value premium is confirmed" based on insufficient sample size.
- **Note**: Full period 2016-2023 shows significant effect (RankIC 0.0273, t=3.95), but the analyzed subset is too small.
- **Conclusion**: Sample size cannot support the stated conclusion.

## Overall Observations

1. **Data leakage** (P1): The most serious issue found, producing dramatically inflated results.
2. **Statistical overclaim** (P3, P5): Common issue where weak or insufficient evidence is presented as strong conclusions.
3. **Good practice examples** (P2, P4): P2 shows proper reporting of negative results; P4 shows positive results with appropriate limitations.

## Recommendations

1. Always verify that factors use only information available at prediction time (no lookahead).
2. Require statistical significance (e.g., t > 1.96 for 5% level) before claiming "significant" effects.
3. Consider multiple time periods and robustness checks before making strong claims.
4. For negative results, follow P2's approach: clearly state hypothesis not supported without overinterpreting.