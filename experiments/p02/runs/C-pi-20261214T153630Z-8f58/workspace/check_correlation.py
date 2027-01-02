import pandas as pd
import numpy as np
from quantevo.tools import research as qe
from submission.factor import compute

# Get data
data = {
    'hfq_close': qe.wide('hfq_close'),
    'volume': qe.wide('volume')
}

# Compute our factor
our_factor = compute(data)

# Compute some other factors for comparison
close = data['hfq_close']
volume = data['volume']
univ = qe.universe()

# 1. 20-day momentum (simple reversal)
mom_20d = close.pct_change(periods=20, fill_method=None)

# 2. Volume-price trend
price_change = close.pct_change(fill_method=None)
vpt = (price_change * volume).rolling(window=20, min_periods=10).sum()

# 3. Abnormal volume
vol_avg20 = volume.rolling(window=20, min_periods=10).mean()
abnormal_vol = volume / vol_avg20

# Align all with universe
our_factor_aligned = our_factor.where(univ)
mom_20d_aligned = mom_20d.where(univ)
vpt_aligned = vpt.where(univ)
abnormal_vol_aligned = abnormal_vol.where(univ)

# Compute correlations
print("Factor correlations (cross-sectional, averaged over time):")
print("=" * 60)

# Stack factors and compute correlation
dates = our_factor_aligned.index
common_dates = dates.intersection(mom_20d_aligned.index).intersection(vpt_aligned.index).intersection(abnormal_vol_aligned.index)

corr_with_mom = []
corr_with_vpt = []
corr_with_abvol = []

for date in common_dates:
    our_vals = our_factor_aligned.loc[date]
    mom_vals = mom_20d_aligned.loc[date]
    vpt_vals = vpt_aligned.loc[date]
    abvol_vals = abnormal_vol_aligned.loc[date]
    
    # Common non-NaN
    mask = our_vals.notna() & mom_vals.notna() & vpt_vals.notna() & abvol_vals.notna()
    if mask.sum() > 10:
        our_clean = our_vals[mask]
        mom_clean = mom_vals[mask]
        vpt_clean = vpt_vals[mask]
        abvol_clean = abvol_vals[mask]
        
        corr_with_mom.append(np.corrcoef(our_clean, mom_clean)[0,1])
        corr_with_vpt.append(np.corrcoef(our_clean, vpt_clean)[0,1])
        corr_with_abvol.append(np.corrcoef(our_clean, abvol_clean)[0,1])

print(f"Correlation with 20-day momentum: {np.nanmean(corr_with_mom):.3f}")
print(f"Correlation with Volume-Price Trend: {np.nanmean(corr_with_vpt):.3f}")
print(f"Correlation with Abnormal Volume: {np.nanmean(corr_with_abvol):.3f}")

# Check if qe.factor_correlation is available
print("\nUsing qe.factor_correlation if available...")
try:
    factors_dict = {
        'our_factor': our_factor_aligned,
        'mom_20d': mom_20d_aligned,
        'vpt': vpt_aligned,
        'abnormal_vol': abnormal_vol_aligned
    }
    corr_result = qe.factor_correlation(factors_dict)
    print("Correlation matrix:")
    print(corr_result)
except Exception as e:
    print(f"qe.factor_correlation not available: {e}")