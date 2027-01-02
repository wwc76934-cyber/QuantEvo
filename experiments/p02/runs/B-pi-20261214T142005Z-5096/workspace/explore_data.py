import pandas as pd
import numpy as np
from quantevo.tools import research as qe

print("=== Data Exploration ===")

# Check data coverage
coverage = qe.describe_coverage()
print("\nCoverage summary:")
print(coverage.describe())

print("\nFirst few rows of coverage:")
print(coverage.head())

print("\nLast few rows of coverage:")
print(coverage.tail())

# Get universe
univ = qe.universe()
print(f"\nUniverse shape: {univ.shape}")
print(f"Date range: {univ.index[0]} to {univ.index[-1]}")

# Get prices
prices = qe.wide("hfq_close")
print(f"\nPrices shape: {prices.shape}")
print(f"Sample of prices:")
print(prices.iloc[:5, :5])

# Check forward returns
fwd_returns = qe.forward_return(horizon=5)
print(f"\nForward returns (5-day) shape: {fwd_returns.shape}")
print(f"Sample forward returns:")
print(fwd_returns.iloc[:5, :5])

# Check basic statistics of forward returns
fwd_flat = fwd_returns.values.flatten()
fwd_flat = fwd_flat[~np.isnan(fwd_flat)]
print(f"\nForward returns (5-day) stats:")
print(f"Mean: {np.mean(fwd_flat):.6f}")
print(f"Std: {np.std(fwd_flat):.6f}")
print(f"Min: {np.min(fwd_flat):.6f}")
print(f"Max: {np.max(fwd_flat):.6f}")
print(f"N observations: {len(fwd_flat)}")