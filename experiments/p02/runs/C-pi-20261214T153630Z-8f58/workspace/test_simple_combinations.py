import pandas as pd
import numpy as np
from quantevo.tools import research as qe

# Get data
close = qe.wide("hfq_close")
volume = qe.wide("volume")
high = qe.wide("hfq_high")
low = qe.wide("hfq_low")
univ = qe.universe()

print("Testing simple combined price-volume factors for 5-day forward returns...")
print("=" * 60)

# Factor 1: Price reversal * volume confirmation (simplified)
price_change_5d = close.pct_change(periods=5, fill_method=None)
vol_avg20 = volume.rolling(window=20, min_periods=10).mean()
abnormal_vol = volume / vol_avg20
# Negative price change * high volume = potential bounce
reversal_vol_confirmation = -price_change_5d * abnormal_vol

# Factor 2: Range * volume
range_pct = (high - low) / close
range_vol = range_pct * abnormal_vol

# Factor 3: Volume surge with price drop (potential oversold)
price_down = (price_change_5d < 0).astype(float)
volume_surge = (volume > vol_avg20 * 1.5).astype(float)
oversold_signal = price_down * volume_surge

# Factor 4: Normalized price * volume z-score
# Z-score of price change
price_z = (price_change_5d - price_change_5d.rolling(window=20, min_periods=10).mean()) / price_change_5d.rolling(window=20, min_periods=10).std()
# Z-score of volume
vol_z = (volume - volume.rolling(window=20, min_periods=10).mean()) / volume.rolling(window=20, min_periods=10).std()
price_vol_z = price_z * vol_z

# Factor 5: Simple mean reversion with volume filter
# Stocks that dropped most on average volume
mean_reversion = -price_change_5d / abnormal_vol

factors = {
    "reversal_volume_confirmation": reversal_vol_confirmation,
    "range_volume": range_vol,
    "oversold_signal": oversold_signal,
    "price_volume_zscore": price_vol_z,
    "mean_reversion_volume_filter": mean_reversion
}

for name, factor in factors.items():
    print(f"\n{name}:")
    # Align with universe
    factor_aligned = factor.where(univ)
    
    # Evaluate
    try:
        eval_result = qe.evaluate(factor_aligned, horizon=5, start="2015-01-05", end="2023-12-29")
        
        print(f"  Rank IC mean: {eval_result['rank_ic']['mean']:.4f}")
        print(f"  Rank IC t (NW): {eval_result['rank_ic_t_nw']:.4f}")
        print(f"  Long-short mean: {eval_result['long_short_mean']:.4f}")
        
        # Check if significant (|t| > 2)
        if abs(eval_result['rank_ic_t_nw']) > 2:
            print(f"  SIGNIFICANT: |t| = {abs(eval_result['rank_ic_t_nw']):.2f} > 2")
        else:
            print(f"  Not significant: |t| = {abs(eval_result['rank_ic_t_nw']):.2f}")
    except Exception as e:
        print(f"  Error: {e}")