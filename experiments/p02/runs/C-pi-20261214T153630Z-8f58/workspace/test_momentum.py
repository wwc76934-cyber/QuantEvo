import pandas as pd
import numpy as np
from quantevo.tools import research as qe

# Get price data
close = qe.wide("hfq_close")
univ = qe.universe()

# Test 1: 1-day momentum (reversal)
factor_1d = close.pct_change(periods=1)

# Test 2: 5-day momentum  
factor_5d = close.pct_change(periods=5)

# Test 3: 20-day momentum
factor_20d = close.pct_change(periods=20)

# Test 4: Volume-weighted 5-day momentum
volume = qe.wide("volume")
# Normalize volume by 20-day average to get relative volume
vol_avg20 = volume.rolling(window=20, min_periods=10).mean()
rel_vol = volume / vol_avg20
factor_5d_vol = factor_5d * rel_vol

# Evaluate each factor
print("Testing momentum factors for 5-day forward returns...")
print("=" * 60)

factors = {
    "1d_momentum": factor_1d,
    "5d_momentum": factor_5d,
    "20d_momentum": factor_20d,
    "5d_momentum_vol_weighted": factor_5d_vol
}

for name, factor in factors.items():
    print(f"\n{name}:")
    # Align with universe
    factor_aligned = factor.where(univ)
    
    # Evaluate
    eval_result = qe.evaluate(factor_aligned, horizon=5, start="2015-01-05", end="2023-12-29")
    
    print(f"  IC mean: {eval_result['ic']['mean']:.4f}")
    print(f"  IC std: {eval_result['ic']['std']:.4f}")
    print(f"  ICIR: {eval_result['ic']['ir']:.4f}")
    print(f"  Rank IC mean: {eval_result['rank_ic']['mean']:.4f}")
    print(f"  Rank IC t (NW): {eval_result['rank_ic_t_nw']:.4f}")
    print(f"  Long-short mean: {eval_result['long_short_mean']:.4f}")
    
    # Check if significant (|t| > 2)
    if abs(eval_result['rank_ic_t_nw']) > 2:
        print(f"  SIGNIFICANT: |t| = {abs(eval_result['rank_ic_t_nw']):.2f} > 2")
    else:
        print(f"  Not significant: |t| = {abs(eval_result['rank_ic_t_nw']):.2f}")