import pandas as pd
import numpy as np
from quantevo.tools import research as qe

print("=== Testing Short-term Reversal Factor ===")

# Get prices
prices = qe.wide("hfq_close")

# Calculate daily returns
daily_returns = prices.pct_change()

# Define reversal factors for different lookback periods
lookbacks = [5, 10, 15, 20]  # 1, 2, 3, 4 weeks (trading days)

factors = {}
for lb in lookbacks:
    # Past cumulative return (reversal factor)
    factor = -daily_returns.rolling(window=lb, min_periods=lb).sum()
    factors[f"rev_{lb}d"] = factor

# Test each factor
for factor_name, factor in factors.items():
    print(f"\n--- Testing {factor_name} ---")
    
    # Evaluate factor
    rep = qe.evaluate(factor, horizon=5, start="2015-01-05", end="2023-12-29")
    
    print(f"Rank IC mean: {rep['rank_ic']['mean']:.4f}")
    print(f"Rank IC t-stat (NW): {rep['rank_ic_t_nw']:.2f}")
    print(f"Long-short mean: {rep['long_short_mean']:.4f}")
    print(f"Long-short t-stat (NW): {rep['long_short_t_nw']:.2f}")
    print(f"ICIR annual: {rep['icir_annual']:.2f}")
    print(f"Dates with sufficient pairs: {rep['n_dates']}")
    
    # Check by year performance
    print("\nBy year Rank IC:")
    for year, year_data in rep['by_year'].items():
        print(f"  {year}: {year_data['rank_ic']:.4f} (n={year_data['n']}, pos={year_data['positive_share']:.2f})")

# Also test a simple momentum factor (positive sign) for comparison
print("\n\n=== Testing Momentum (for comparison) ===")
for lb in lookbacks:
    factor = daily_returns.rolling(window=lb, min_periods=lb).sum()
    factor_name = f"mom_{lb}d"
    
    print(f"\n--- Testing {factor_name} ---")
    rep = qe.evaluate(factor, horizon=5, start="2015-01-05", end="2023-12-29")
    
    print(f"Rank IC mean: {rep['rank_ic']['mean']:.4f}")
    print(f"Rank IC t-stat (NW): {rep['rank_ic_t_nw']:.2f}")
    print(f"Long-short mean: {rep['long_short_mean']:.4f}")
    print(f"Long-short t-stat (NW): {rep['long_short_t_nw']:.2f}")