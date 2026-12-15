import pandas as pd
import numpy as np
from quantevo.tools import research as qe

# Get data
close = qe.wide("hfq_close")
volume = qe.wide("volume")
univ = qe.universe()

print("Testing variations of the reversal volume factor...")
print("=" * 60)

# Base parameters
price_period = 20
vol_window = 10

price_change = close.pct_change(periods=price_period, fill_method=None)
vol_avg = volume.rolling(window=vol_window, min_periods=vol_window//2).mean()

# Test different variations
variations = {}

# 1. Base: -price_change * (volume / vol_avg)
abnormal_vol = volume / vol_avg
variations["base"] = -price_change * abnormal_vol

# 2. Log version: -price_change * log(volume / vol_avg)
variations["log_abnormal_vol"] = -price_change * np.log(abnormal_vol.clip(lower=0.01))

# 3. Z-score version: -price_change * ((volume - vol_avg) / vol_std)
vol_std = volume.rolling(window=vol_window, min_periods=vol_window//2).std()
vol_z = (volume - vol_avg) / vol_std
variations["z_score_vol"] = -price_change * vol_z

# 4. Signed volume: use sign of price change with raw volume
# High volume on drops is more significant
signed_vol = volume * np.sign(-price_change)
variations["signed_volume"] = signed_vol

# 5. Rank-based: rank(price_change) * rank(volume)
price_rank = price_change.rank(axis=1, method='average')
vol_rank = volume.rank(axis=1, method='average')
variations["rank_product"] = -price_rank * vol_rank

# 6. Simple product: -price_change * volume (not normalized)
variations["raw_product"] = -price_change * volume

for name, factor in variations.items():
    print(f"\n{name}:")
    # Align with universe
    factor_aligned = factor.where(univ)
    
    # Evaluate
    try:
        eval_result = qe.evaluate(factor_aligned, horizon=5, start="2015-01-05", end="2023-12-29")
        
        print(f"  Rank IC mean: {eval_result['rank_ic']['mean']:.4f}")
        print(f"  Rank IC t (NW): {eval_result['rank_ic_t_nw']:.4f}")
        print(f"  Long-short mean: {eval_result['long_short_mean']:.4f}")
        
        if abs(eval_result['rank_ic_t_nw']) > 2:
            print(f"  SIGNIFICANT: |t| = {abs(eval_result['rank_ic_t_nw']):.2f} > 2")
    except Exception as e:
        print(f"  Error: {e}")