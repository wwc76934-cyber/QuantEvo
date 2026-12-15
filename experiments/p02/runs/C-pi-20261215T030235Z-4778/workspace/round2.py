import pandas as pd
import numpy as np
from quantevo.tools import research as qe

print("=== ROUND 2: Refining Volume-Based Factors ===\n")

# Get data
close = qe.wide("hfq_close")
volume = qe.wide("volume")
returns = close.pct_change(fill_method=None)
univ = qe.universe().astype(bool)

# Helper function to evaluate factor
def evaluate_factor(factor, name, horizon=5):
    print(f"\n--- Testing: {name} ---")
    rep = qe.evaluate(factor, horizon=horizon)
    
    print(f"Rank IC Mean: {rep['rank_ic']['mean']:.4f}")
    print(f"Rank IC t-stat (NW): {rep['rank_ic_t_nw']:.2f}")
    print(f"Rank IC IR: {rep['rank_ic']['ir']:.4f}")
    print(f"Long-Short Mean: {rep['long_short_mean']:.4f}")
    print(f"Long-Short t-stat (NW): {rep['long_short_t_nw']:.2f}")
    
    # Check significance
    if abs(rep['rank_ic_t_nw']) > 2.0:
        print("✓ Statistically significant (|t| > 2)")
    else:
        print("✗ Not statistically significant")
    
    return rep

# Hypothesis 1: Volume z-score (relative to recent history)
print("\n=== Hypothesis 1: Volume Z-Score ===")
def volume_zscore(vol_data, window=20):
    mean = vol_data.rolling(window=window, min_periods=5).mean()
    std = vol_data.rolling(window=window, min_periods=5).std()
    zscore = (vol_data - mean) / std
    return zscore

factor1 = volume_zscore(volume, window=20)
factor1 = factor1.where(univ)
rep1 = evaluate_factor(factor1, "Volume Z-Score (20-day)")

# Hypothesis 2: Abnormal volume (volume vs expected based on recent avg)
print("\n=== Hypothesis 2: Abnormal Volume ===")
# Volume relative to 20-day average
vol_avg_20 = volume.rolling(window=20, min_periods=5).mean()
abnormal_vol = volume / vol_avg_20 - 1
factor2 = abnormal_vol
factor2 = factor2.where(univ)
rep2 = evaluate_factor(factor2, "Abnormal Volume (vs 20-day avg)")

# Hypothesis 3: Volume persistence (days with high volume)
print("\n=== Hypothesis 3: Volume Persistence ===")
# Count of days in past 5 where volume > 80th percentile
vol_perc_20 = volume.rolling(window=20, min_periods=5).apply(
    lambda x: (x <= x.iloc[-1]).sum() / x.notna().sum() if x.notna().sum() > 0 else np.nan, 
    raw=False
)
high_vol_mask = vol_perc_20 > 0.8
persistence = high_vol_mask.rolling(window=5, min_periods=1).sum()
factor3 = persistence
factor3 = factor3.where(univ)
rep3 = evaluate_factor(factor3, "Volume Persistence (high vol days in past 5)")

# Hypothesis 4: Volume-price divergence
print("\n=== Hypothesis 4: Volume-Price Divergence ===")
# Absolute return * inverse volume percentile (low volume + large move)
abs_return = returns.abs()
low_vol_perc = 1 - vol_perc_20  # Inverse: low volume = high score
factor4 = abs_return * low_vol_perc
factor4 = factor4.where(univ)
rep4 = evaluate_factor(factor4, "Volume-Price Divergence (|return| × low vol)")

# Hypothesis 5: Refined raw volume with market cap adjustment
print("\n=== Hypothesis 5: Market-Cap Adjusted Volume ===")
# Get float market cap
float_mv = qe.wide("float_mv")
# Volume turnover (volume / shares outstanding proxy)
# Use float market cap as proxy for size
volume_turnover = volume / (float_mv / close)  # Rough shares outstanding
factor5 = volume_turnover
factor5 = factor5.where(univ & (float_mv > 0))
rep5 = evaluate_factor(factor5, "Volume Turnover (volume/shares)")

# Hypothesis 6: Log volume (from Round 1 but properly implemented)
print("\n=== Hypothesis 6: Log Volume ===")
log_volume = np.log1p(volume)
factor6 = log_volume
factor6 = factor6.where(univ)
rep6 = evaluate_factor(factor6, "Log Volume")

print("\n=== Round 2 Summary ===")
print("Best performers:")
print(f"1. Log Volume: Rank IC = {rep6['rank_ic']['mean']:.4f}, t = {rep6['rank_ic_t_nw']:.2f}")
print(f"2. Raw Volume: Previously Rank IC = -0.0461, t = -7.67")
print(f"3. Volume Z-Score: Rank IC = {rep1['rank_ic']['mean']:.4f}, t = {rep1['rank_ic_t_nw']:.2f}")

print("\nWill proceed to Round 3 for final factor selection and robustness checks.")