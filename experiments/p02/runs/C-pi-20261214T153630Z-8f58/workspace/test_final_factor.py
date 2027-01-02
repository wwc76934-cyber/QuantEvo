import pandas as pd
import numpy as np
from quantevo.tools import research as qe
from submission.factor import compute

# Get data for testing
data = {
    'hfq_close': qe.wide('hfq_close'),
    'volume': qe.wide('volume')
}

# Compute factor
factor = compute(data)

# Evaluate
print("Testing final factor implementation...")
print("=" * 60)

eval_result = qe.evaluate(factor, horizon=5, start="2015-01-05", end="2023-12-29")

print(f"Rank IC mean: {eval_result['rank_ic']['mean']:.4f}")
print(f"Rank IC std: {eval_result['rank_ic']['std']:.4f}")
print(f"Rank IC t (NW): {eval_result['rank_ic_t_nw']:.4f}")
print(f"ICIR annual: {eval_result['icir_annual']:.4f}")
print(f"Long-short mean: {eval_result['long_short_mean']:.4f}")
print(f"Long-short t (NW): {eval_result['long_short_t_nw']:.4f}")
print(f"Median pairs per day: {eval_result['median_pairs']:.0f}")

print("\nYear-by-year performance:")
for year, stats in sorted(eval_result['by_year'].items()):
    print(f"  {year}: Rank IC = {stats['rank_ic']:.4f}, "
          f"positive {stats['positive_share']:.1%}, "
          f"n={stats['n']}")

print("\nQuantile returns (mean % per 5 days):")
for q, ret in eval_result['quantile_mean_return'].items():
    print(f"  {q}: {ret:.4%}")

# Check factor properties
print(f"\nFactor statistics:")
print(f"  Shape: {factor.shape}")
print(f"  Non-missing: {factor.notna().sum().sum():,}")
print(f"  Mean: {factor.mean().mean():.2f}")
print(f"  Std: {factor.stack().std():.2f}")
print(f"  Min: {factor.min().min():.2f}")
print(f"  Max: {factor.max().max():.2f}")