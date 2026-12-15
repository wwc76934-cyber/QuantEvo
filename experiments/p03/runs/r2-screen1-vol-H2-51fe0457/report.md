# Factor Evaluation Report: Trailing 10-Session Volatility

## Hypothesis
Higher trailing 10-session volatility predicts LOWER forward returns.

## Implementation
- Computed 10-session trailing volatility as annualized population standard deviation (ddof=0) of ten one-session hfq_close log returns
- Annualized by multiplying by sqrt(252)
- Required full window (min_periods=10)
- Assigned direction: -1 (higher volatility → lower forward returns)

## Results
- Days with valid IC: 468
- Mean daily RankIC: -0.06076
- Newey-West t-statistic (10 lags): -3.7967
- Two-sided p-value: 0.000147
- Annual mean IC: 
  - 2022: -0.05502
  - 2023: -0.06640

## Statistical Significance
All criteria met:
1. ≥100 days with valid IC: ✓ (468 days)
2. |mean| ≥ 0.01: ✓ (0.06076 > 0.01)
3. Two-sided normal p ≤ 0.05: ✓ (0.000147 < 0.05)

## Verdict: Supports
The evidence supports the hypothesis. Higher trailing 10-session volatility negatively predicts forward 5-day returns with statistically significant negative RankIC.

## Limitations
1. **Time period**: Only 2022-2023 data, which may not represent all market regimes
2. **CSI500 universe**: Results specific to CSI500 constituents; may not generalize to broader market
3. **Lookahead bias**: Uses close prices for volatility calculation; ensure no future information leakage
4. **Missing data**: No imputation applied; factor values NaN for inactive observations
5. **Horizon**: Fixed 5-day forward returns; different horizons may yield different results
6. **Volatility calculation**: Population standard deviation (ddof=0) used; sample standard deviation (ddof=1) might differ

## Why Negative Evidence Could Be Valid
If results had shown positive IC (contradicting hypothesis), several explanations could apply:
1. **Risk premium**: Higher volatility stocks may command higher expected returns as compensation for risk
2. **Mean reversion**: After high volatility periods, prices may rebound
3. **Liquidity effects**: High volatility often accompanies high liquidity, potentially supporting prices
4. **Market regime dependence**: Relationship may reverse in different market environments
5. **Measurement issues**: 10-session window may capture noise rather than true volatility
6. **Non-linear relationships**: Simple linear RankIC may miss complex interactions

## Conclusion
The implemented factor shows statistically significant predictive power in the expected direction. The negative RankIC suggests that stocks with higher recent volatility tend to underperform in the subsequent 5-day period within the CSI500 universe during 2022-2023.