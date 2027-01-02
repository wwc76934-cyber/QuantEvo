import pandas as pd
import numpy as np
from quantevo.tools import research as qe

# Get data
close = qe.wide("hfq_close")
volume = qe.wide("volume")
univ = qe.universe()

print("Testing combined price-volume factors for 5-day forward returns...")
print("=" * 60)

# Factor 1: Price reversal * volume confirmation
# Stocks that went down on high volume might bounce back
price_change = close.pct_change(periods=5, fill_method=None)
vol_avg20 = volume.rolling(window=20, min_periods=10).mean()
abnormal_vol = volume / vol_avg20
# Negative price change * high volume = potential bounce
reversal_vol_confirmation = -price_change * abnormal_vol

# Factor 2: Residual volume (volume not explained by price move)
# Regress volume on absolute price change
abs_price_change = np.abs(close.pct_change(fill_method=None))
# Rolling regression of volume ~ abs(price_change)
window = 20
residual_volume = pd.DataFrame(index=volume.index, columns=volume.columns)
for col in volume.columns:
    for i in range(window, len(volume)):
        start_idx = i - window
        end_idx = i
        vol_window = volume.iloc[start_idx:end_idx][col].values
        price_window = abs_price_change.iloc[start_idx:end_idx][col].values
        
        # Remove NaN pairs
        mask = ~np.isnan(vol_window) & ~np.isnan(price_window)
        if mask.sum() > 10:
            vol_clean = vol_window[mask]
            price_clean = price_window[mask]
            if len(vol_clean) > 5 and len(price_clean) > 5:
                # Simple regression: volume = a + b*|price_change|
                b = np.cov(vol_clean, price_clean)[0,1] / np.var(price_clean)
                a = np.mean(vol_clean) - b * np.mean(price_clean)
                predicted = a + b * abs_price_change.iloc[i][col]
                actual = volume.iloc[i][col]
                if not np.isnan(predicted) and not np.isnan(actual) and predicted != 0:
                    residual_volume.iloc[i][col] = actual / predicted - 1
# Fill early values
residual_volume = residual_volume.ffill()

# Factor 3: Volume acceleration
vol_change = volume.pct_change(periods=5, fill_method=None)
price_change_5d = close.pct_change(periods=5, fill_method=None)
# Volume acceleration with same sign as price change
volume_acceleration = vol_change * np.sign(price_change_5d)

# Factor 4: High-low range with volume
high = qe.wide("hfq_high")
low = qe.wide("hfq_low")
range_pct = (high - low) / close
range_vol = range_pct * abnormal_vol

# Factor 5: Simple interaction: rank(price_change) * rank(volume)
price_rank = close.pct_change(periods=5, fill_method=None).rank(axis=1, method='average')
volume_rank = volume.rank(axis=1, method='average')
rank_interaction = price_rank * volume_rank

factors = {
    "reversal_volume_confirmation": reversal_vol_confirmation,
    "residual_volume": residual_volume,
    "volume_acceleration": volume_acceleration,
    "range_volume": range_vol,
    "rank_interaction": rank_interaction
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