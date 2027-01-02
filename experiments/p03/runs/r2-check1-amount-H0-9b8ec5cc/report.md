# Factor Evaluation Report

## Hypothesis
High traded value (amount) relative to its recent 12-session mean predicts HIGHER future returns.

## Factor Construction
- Factor = Today's amount / trailing 12-session mean amount (including today)
- Window: 12 sessions, full window (min_periods=1)
- Data: CSI500 panel, 2022-2023
- No imputation, NaN values preserved

## Evaluation Results
- Trading days: 484
- Mean daily RankIC: -0.007863
- Newey-West t-statistic (10 lags): -0.9714
- Two-sided p-value: 0.331371
- Annualized mean IC: -0.124821

## Statistical Evidence Criteria
1. Minimum 100 trading days: ✓ Met
2. |Mean IC| ≥ 0.01: ✗ Not met (0.0079)
3. Two-sided p ≤ 0.05: ✗ Not met (0.3314)

## Verdict: INSUFFICIENT
Absolute mean IC (0.0079) < 0.01 threshold

## Directional Analysis
- Assigned direction: +1 (predicts HIGHER returns)
- Observed mean IC: -0.007863
- Sign alignment: Negative

## Limitations
1. **Time period limited**: Only 2022-2023 data available, may not capture full market cycles
2. **CSI500 universe**: Results may not generalize to broader market
3. **Simple factor construction**: No adjustment for market capitalization or other controls
4. **Short evaluation horizon**: 5-day horizon may not capture longer-term effects
5. **Potential lookahead bias**: Rolling mean uses current day's amount, but this is intentional per factor definition

## Why Negative Evidence May Be Valid
If the factor shows negative predictive power (negative IC with statistical significance), this could indicate:
1. **Overreaction hypothesis**: High trading volume may signal overbought conditions leading to mean reversion
2. **Liquidity premium**: Stocks with unusually high trading may already have incorporated information
3. **Market microstructure effects**: Large trades may be institutional exits rather than informed buying
4. **Chinese market peculiarities**: A-shares may exhibit different patterns than developed markets

Negative evidence would challenge the initial hypothesis but still provide valuable insights about market behavior.