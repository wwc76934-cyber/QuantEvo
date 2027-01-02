import pandas as pd
import numpy as np
from quantevo.tools import research as qe

# Get data
close = qe.wide("hfq_close")
high = qe.wide("hfq_high")
low = qe.wide("hfq_low")
volume = qe.wide("volume")
amount = qe.wide("amount")
univ = qe.universe()

# Test various volume factors
print("Testing volume-based factors for 5-day forward returns...")
print("=" * 60)

# Factor 1: Abnormal volume (volume / 20-day average)
vol_avg20 = volume.rolling(window=20, min_periods=10).mean()
abnormal_vol = volume / vol_avg20

# Factor 2: Volume-price trend (VPT)
# VPT = cumulative sum of (price change % * volume)
price_change = close.pct_change(fill_method=None)
vpt = (price_change * volume).rolling(window=20, min_periods=10).sum()

# Factor 3: Money Flow Index (simplified)
# Typical price = (high + low + close) / 3
typical_price = (high + low + close) / 3
price_change_tp = typical_price.diff()
# Raw money flow = typical price * volume
raw_mf = typical_price * volume
# Positive/negative money flow
positive_mf = raw_mf.where(price_change_tp > 0, 0)
negative_mf = raw_mf.where(price_change_tp < 0, 0)
# 14-day money flow ratio
pos_mf_14 = positive_mf.rolling(window=14, min_periods=7).sum()
neg_mf_14 = negative_mf.rolling(window=14, min_periods=7).sum()
money_flow_ratio = pos_mf_14 / neg_mf_14
money_flow_ratio = money_flow_ratio.replace([np.inf, -np.inf], np.nan)
mfi = 100 - (100 / (1 + money_flow_ratio))

# Factor 4: Volume-weighted average price deviation
# VWAP = cumulative(price * volume) / cumulative(volume)
vwap_numerator = (close * volume).rolling(window=20, min_periods=10).sum()
vwap_denominator = volume.rolling(window=20, min_periods=10).sum()
vwap = vwap_numerator / vwap_denominator
vwap_deviation = (close - vwap) / vwap

# Factor 5: Turnover (reported turnover %)
turn = qe.wide("turn")
turn_avg20 = turn.rolling(window=20, min_periods=10).mean()
abnormal_turn = turn / turn_avg20

# Factor 6: Dollar volume (amount) growth
amount_avg20 = amount.rolling(window=20, min_periods=10).mean()
dollar_vol_growth = amount / amount_avg20

factors = {
    "abnormal_volume": abnormal_vol,
    "volume_price_trend": vpt,
    "money_flow_index": mfi,
    "vwap_deviation": vwap_deviation,
    "abnormal_turnover": abnormal_turn,
    "dollar_volume_growth": dollar_vol_growth
}

for name, factor in factors.items():
    print(f"\n{name}:")
    # Align with universe
    factor_aligned = factor.where(univ)
    
    # Evaluate
    eval_result = qe.evaluate(factor_aligned, horizon=5, start="2015-01-05", end="2023-12-29")
    
    print(f"  Rank IC mean: {eval_result['rank_ic']['mean']:.4f}")
    print(f"  Rank IC t (NW): {eval_result['rank_ic_t_nw']:.4f}")
    print(f"  Long-short mean: {eval_result['long_short_mean']:.4f}")
    
    # Check if significant (|t| > 2)
    if abs(eval_result['rank_ic_t_nw']) > 2:
        print(f"  SIGNIFICANT: |t| = {abs(eval_result['rank_ic_t_nw']):.2f} > 2")
    else:
        print(f"  Not significant: |t| = {abs(eval_result['rank_ic_t_nw']):.2f}")