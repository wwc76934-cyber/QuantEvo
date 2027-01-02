import pandas as pd
import numpy as np
from quantevo.tools import research as qe

print("=== ROUND 1: Testing Basic Price-Volume Hypotheses ===\n")

# Get data
close = qe.wide("hfq_close")
volume = qe.wide("volume")
turn = qe.wide("turn")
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

# Hypothesis 1: Simple volume-weighted returns (volume * return)
print("\n=== Hypothesis 1: Volume-Weighted Returns ===")
# Calculate daily returns
returns = close.pct_change()
# Volume-weighted returns (using log volume to reduce skew)
log_volume = np.log1p(volume)
factor1 = returns * log_volume
# Apply universe mask
factor1 = factor1.where(univ)
evaluate_factor(factor1, "Volume-Weighted Returns")

# Hypothesis 2: Turnover momentum (recent turnover trend)
print("\n=== Hypothesis 2: Turnover Momentum ===")
# 5-day turnover trend (slope) using rolling regression
def turnover_trend_simple(turn_data, window=5):
    # Simple difference approach instead of regression for speed
    return turn_data.rolling(window=window, min_periods=3).mean() - turn_data.shift(window).rolling(window=window, min_periods=3).mean()

factor2 = turnover_trend_simple(turn, window=5)
factor2 = factor2.where(univ)
evaluate_factor(factor2, "Turnover Momentum (5-day trend)")

# Hypothesis 3: Volume confirmation (high volume with positive returns)
print("\n=== Hypothesis 3: Volume Confirmation ===")
# Returns * volume percentile using rolling rank
vol_perc = volume.rolling(window=20, min_periods=5).apply(lambda x: (x <= x.iloc[-1]).sum() / x.notna().sum() if x.notna().sum() > 0 else np.nan, raw=False)
factor3 = returns * vol_perc  # Positive returns on high volume get high score
factor3 = factor3.where(univ)
evaluate_factor(factor3, "Volume Confirmation (Return × Volume Percentile)")

# Hypothesis 4: Low-volume reversal
print("\n=== Hypothesis 4: Low-Volume Reversal ===")
# Negative returns on low volume (expect reversal)
low_vol_threshold = 0.3  # Bottom 30% volume
low_vol_mask = vol_perc < low_vol_threshold
factor4 = -returns  # Negative of returns (expect reversal)
factor4 = factor4.where(low_vol_mask & univ)
evaluate_factor(factor4, "Low-Volume Reversal")

# Hypothesis 5: Simple volume rank (test volume alone)
print("\n=== Hypothesis 5: Simple Volume Rank ===")
factor5 = volume.copy()
factor5 = factor5.where(univ)
evaluate_factor(factor5, "Raw Volume")

print("\n=== Summary of Round 1 ===")
print("Will analyze results and decide next steps in Round 2.")