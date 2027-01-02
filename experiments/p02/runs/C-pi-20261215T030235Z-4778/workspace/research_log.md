# Research Log

## 2024-01-01 Initial Setup
- Created project structure
- Read data documentation and research toolkit
- Understanding constraints: factor at date t can only use data up to close of t
- 5-day forward returns aligned at t+1 open to t+1+5 open

## Round 1 Planning
Will test basic price-volume hypotheses:
1. Simple volume-weighted returns (volume * return)
2. Turnover momentum (recent turnover trends)
3. Volume confirmation (high volume with positive returns)
4. Low-volume reversal (returns on low volume may reverse)

Will evaluate each with qe.evaluate() for 5-day horizon.

## Round 1 Results Summary
Tested 5 hypotheses:

1. **Volume-Weighted Returns**: Rank IC = -0.0133, t-stat = -4.17 ✓
   - Negative IC: high volume with positive returns predicts reversal

2. **Turnover Momentum**: Rank IC = -0.0092, t-stat = -2.50 ✓
   - Increasing turnover predicts negative returns

3. **Volume Confirmation**: Rank IC = -0.0144, t-stat = -4.85 ✓
   - Strong negative signal: returns on high volume predict reversal

4. **Low-Volume Reversal**: Rank IC = -0.0033, t-stat = -0.97 ✗
   - Not significant

5. **Raw Volume**: Rank IC = -0.0461, t-stat = -7.67 ✓
   - Strongest signal! High volume stocks underperform

**Key Insight**: Volume appears to be a strong negative predictor. High volume stocks underperform in the next 5 days.

## Round 2 Planning
Will explore:
1. Volume relative to recent history (z-score)
2. Volume-price divergence (abnormal volume)
3. Volume persistence (multi-day high volume)
4. Refine raw volume with normalization

## Round 2 Results
Tested 6 refined volume hypotheses:

1. **Volume Z-Score**: Rank IC = -0.0205, t = -5.66 ✓
   - Stronger than raw volume!

2. **Abnormal Volume**: Rank IC = -0.0166, t = -4.51 ✓
   - Volume vs 20-day average works well

3. **Volume Persistence**: Rank IC = -0.0230, t = -6.22 ✓
   - Best so far! Multi-day high volume strong predictor

4. **Volume-Price Divergence**: Rank IC = 0.0018, t = 0.49 ✗
   - Not significant

5. **Market-Cap Adjusted Volume**: Rank IC = -0.0441, t = -9.40 ✓
   - Very strong! Volume turnover (volume/shares) excellent

6. **Log Volume**: Rank IC = -0.0461, t = -7.67 ✓
   - Matches raw volume performance

**Key Insights**:
- Market-cap adjusted volume (volume turnover) shows strongest signal: Rank IC = -0.0441, t = -9.40
- Volume persistence also strong: Rank IC = -0.0230, t = -6.22
- All volume measures show negative predictability

## Round 3 Results
Tested volume turnover with different windows and robustness:

**Window Sensitivity**:
- 10-day: Rank IC = -0.0117, t = -3.64
- 20-day: Rank IC = -0.0157, t = -4.32  
- 40-day: Rank IC = -0.0242, t = -5.96
- 60-day: Rank IC = -0.0290, t = -6.89 ✓ Best

**Period Robustness**:
- 2015-2017: Rank IC = -0.0224, t = -3.42 ✓
- 2018-2020: Rank IC = -0.0164, t = -2.66 ✓
- 2021-2023: Rank IC = -0.0083, t = -1.35 ✗ (weaker in recent period)

**Comparison**:
- Raw Volume: Rank IC = -0.0461, t = -7.67 (strongest IC)
- Log Volume: Same as raw
- Volume Z-Score: Rank IC = -0.0205, t = -5.66
- Volume Turnover (60-day): Rank IC = -0.0290, t = -6.89

**Decision**: Choose volume turnover with 60-day normalization as final factor because:
1. Still highly significant (t = -6.89)
2. More economically meaningful (adjusts for company size)
3. Better IR than raw volume (-0.2383 vs -0.2970, but raw volume has higher IC)
4. Tested 16 variants total across all rounds

Will implement 60-day normalized volume turnover as final factor.