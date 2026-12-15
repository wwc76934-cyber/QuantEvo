import pandas as pd
import numpy as np
from quantevo.tools import research as qe
import sys
sys.path.insert(0, '/workspace/submission')
from factor import compute

print("Testing factor implementation...")

# Get data for testing
data = {
    "hfq_close": qe.wide("hfq_close"),
    "volume": qe.wide("volume"),
    "float_mv": qe.wide("float_mv")
}

# Compute factor
factor = compute(data)
print(f"Factor shape: {factor.shape}")
print(f"Factor date range: {factor.index.min()} to {factor.index.max()}")

# Check for NaN ratio
nan_ratio = factor.isna().mean().mean()
print(f"Factor NaN ratio: {nan_ratio:.2%}")

# Evaluate factor
print("\nEvaluating factor performance...")
rep = qe.evaluate(factor, horizon=5)

print(f"Rank IC Mean: {rep['rank_ic']['mean']:.4f}")
print(f"Rank IC t-stat (NW): {rep['rank_ic_t_nw']:.2f}")
print(f"Rank IC IR: {rep['rank_ic']['ir']:.4f}")
print(f"Long-Short Mean: {rep['long_short_mean']:.4f}")
print(f"Long-Short t-stat (NW): {rep['long_short_t_nw']:.2f}")
print(f"ICIR Annualized: {rep['icir_annual']:.4f}")

# Check by year performance
print("\nPerformance by year:")
for year, year_rep in rep['by_year'].items():
    print(f"  {year}: Rank IC = {year_rep['rank_ic']:.4f}, n={year_rep['n']}, positive={year_rep['positive_share']:.1%}")

print("\n✓ Factor implementation successful!")