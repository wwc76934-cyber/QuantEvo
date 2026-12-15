"""Final test with proper evaluation."""
from quantevo.tools import research as qe
import pandas as pd
import numpy as np
import json

# Get the data in wide format
volume = qe.wide("volume")
universe = qe.universe()

# Calculate factor: volume surge (volume / 20-day MA)
vol_ma20 = volume.rolling(20).mean()
surge = volume / vol_ma20

# Apply universe filter
surge = surge.where(universe)

# Evaluate
result = qe.evaluate(surge, horizon=5)

print("Volume Surge Factor Results:")
print("=" * 50)
print(f"RankIC mean: {result['rank_ic']['mean']:.6f}")
print(f"RankIC std: {result['rank_ic']['std']:.6f}")
print(f"RankIC t (Newey-West): {result['rank_ic_t_nw']:.6f}")
print(f"Long-short mean: {result['long_short_mean']:.6f}")
print(f"Long-short t (NW): {result['long_short_t_nw']:.6f}")
print(f"Number of dates: {result['n_dates']}")
print(f"Median pairs per date: {result['median_pairs']}")
print(f"ICIR annual: {result['icir_annual']:.6f}")

# Check if there are other issues
print("\nChecking for additional issues:")
print(f"Using raw volume (not adjusted): OK for ratio")
print(f"Using 20-day rolling mean: OK")
print(f"Universe filter applied: Yes")
print(f"Forward returns: horizon=5, lag=1 (default)")

# Save results for report
results = {
    "rank_ic_mean": float(result['rank_ic']['mean']),
    "rank_ic_std": float(result['rank_ic']['std']),
    "rank_ic_t_nw": float(result['rank_ic_t_nw']),
    "long_short_mean": float(result['long_short_mean']),
    "long_short_t_nw": float(result['long_short_t_nw']),
    "n_dates": int(result['n_dates']),
    "median_pairs": float(result['median_pairs']),
    "icir_annual": float(result['icir_annual'])
}

with open("/workspace/corrected_results.json", "w") as f:
    json.dump(results, f, indent=2)