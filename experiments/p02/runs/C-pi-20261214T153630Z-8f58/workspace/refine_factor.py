import pandas as pd
import numpy as np
from quantevo.tools import research as qe

# Get data
close = qe.wide("hfq_close")
volume = qe.wide("volume")
univ = qe.universe()

print("Refining reversal volume confirmation factor...")
print("=" * 60)

# Test different lookback periods for price change
price_periods = [1, 3, 5, 10, 20]
vol_windows = [10, 20, 40, 60]

best_ic = -np.inf
best_params = {}
best_factor = None

for price_period in price_periods:
    for vol_window in vol_windows:
        # Calculate factor
        price_change = close.pct_change(periods=price_period, fill_method=None)
        vol_avg = volume.rolling(window=vol_window, min_periods=vol_window//2).mean()
        abnormal_vol = volume / vol_avg
        factor = -price_change * abnormal_vol
        
        # Align with universe
        factor_aligned = factor.where(univ)
        
        # Evaluate
        try:
            eval_result = qe.evaluate(factor_aligned, horizon=5, start="2015-01-05", end="2023-12-29")
            rank_ic = eval_result['rank_ic']['mean']
            t_stat = eval_result['rank_ic_t_nw']
            
            print(f"Price {price_period}d, Vol window {vol_window}d:")
            print(f"  Rank IC: {rank_ic:.4f}, t-stat: {t_stat:.2f}")
            
            if rank_ic > best_ic:
                best_ic = rank_ic
                best_params = {'price_period': price_period, 'vol_window': vol_window}
                best_factor = factor_aligned.copy()
        except Exception as e:
            print(f"Price {price_period}d, Vol window {vol_window}d: Error - {e}")

print(f"\nBest parameters: {best_params}")
print(f"Best Rank IC: {best_ic:.4f}")

# Evaluate best factor in detail
if best_factor is not None:
    print("\nDetailed evaluation of best factor:")
    eval_result = qe.evaluate(best_factor, horizon=5, start="2015-01-05", end="2023-12-29")
    
    print(f"Rank IC mean: {eval_result['rank_ic']['mean']:.4f}")
    print(f"Rank IC std: {eval_result['rank_ic']['std']:.4f}")
    print(f"Rank IC t (NW): {eval_result['rank_ic_t_nw']:.4f}")
    print(f"Long-short mean: {eval_result['long_short_mean']:.4f}")
    print(f"Long-short t (NW): {eval_result['long_short_t_nw']:.4f}")
    print(f"ICIR annual: {eval_result['icir_annual']:.4f}")
    
    # Check year-by-year consistency
    print("\nYear-by-year Rank IC:")
    for year, stats in eval_result['by_year'].items():
        print(f"  {year}: {stats['rank_ic']:.4f} (positive {stats['positive_share']:.1%}, n={stats['n']})")