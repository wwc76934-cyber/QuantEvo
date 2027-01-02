import pandas as pd
import numpy as np
from quantevo.tools import research as qe

print("=== Testing Reversal Factor Robustness ===")

# Get prices
prices = qe.wide("hfq_close")

# Method 1: Simple pct_change (baseline)
daily_returns = prices.pct_change()

# Method 2: Log returns
log_prices = np.log(prices)
log_returns = log_prices.diff()

# Test different lookbacks with log returns
print("\n--- Log Returns (baseline comparison) ---")
for lb in [5, 10, 15, 20]:
    factor = -log_returns.rolling(window=lb, min_periods=lb).sum()
    rep = qe.evaluate(factor, horizon=5, start="2015-01-05", end="2023-12-29")
    print(f"rev_{lb}d (log): Rank IC={rep['rank_ic']['mean']:.4f}, t={rep['rank_ic_t_nw']:.2f}")

# Method 3: Skip most recent day (avoid microstructure effects)
print("\n--- Skipping Most Recent Day ---")
for lb in [5, 10, 15, 20]:
    # Use returns from t-2 to t-lb-1 (skip t-1)
    factor = -daily_returns.shift(1).rolling(window=lb-1, min_periods=lb-1).sum()
    rep = qe.evaluate(factor, horizon=5, start="2015-01-05", end="2023-12-29")
    print(f"rev_{lb}d (skip t-1): Rank IC={rep['rank_ic']['mean']:.4f}, t={rep['rank_ic_t_nw']:.2f}")

# Method 4: Different weighting (linear decay)
print("\n--- Linear Decay Weighting ---")
for lb in [5, 10, 15, 20]:
    weights = np.arange(1, lb+1)  # More weight to recent returns
    weights = weights / weights.sum()
    
    # Create weighted sum
    factor = pd.DataFrame(0, index=daily_returns.index, columns=daily_returns.columns)
    for i, w in enumerate(weights):
        factor += w * daily_returns.shift(i)
    
    factor = -factor
    rep = qe.evaluate(factor, horizon=5, start="2015-01-05", end="2023-12-29")
    print(f"rev_{lb}d (linear): Rank IC={rep['rank_ic']['mean']:.4f}, t={rep['rank_ic_t_nw']:.2f}")

# Test different holding periods
print("\n=== Testing Different Holding Periods (20-day reversal) ===")
for horizon in [1, 3, 5, 10, 20]:
    factor = -daily_returns.rolling(window=20, min_periods=20).sum()
    rep = qe.evaluate(factor, horizon=horizon, start="2015-01-05", end="2023-12-29")
    print(f"Horizon {horizon}d: Rank IC={rep['rank_ic']['mean']:.4f}, t={rep['rank_ic_t_nw']:.2f}, ICIR={rep['icir_annual']:.2f}")

# Check market condition splits
print("\n=== Market Condition Analysis ===")
# Use index returns to define up/down markets
index_prices = qe.wide("hfq_close", start="2015-01-05", end="2023-12-29")
index_returns = index_prices.pct_change().mean(axis=1)  # Average stock return as proxy

# Define bull/bear by rolling 60-day market return
market_60d = index_returns.rolling(60).sum()
median_market = market_60d.median()
bull = market_60d > median_market
bear = market_60d <= median_market

# Test reversal in different market conditions
factor = -daily_returns.rolling(window=20, min_periods=20).sum()

print("\n20-day reversal in different market conditions:")
for condition_name, condition_mask in [("Bull", bull), ("Bear", bear)]:
    # Filter dates
    condition_dates = condition_mask[condition_mask].index
    if len(condition_dates) > 0:
        factor_sub = factor.loc[condition_dates]
        rep = qe.evaluate(factor_sub, horizon=5, start=None, end=None)
        print(f"{condition_name} market ({len(condition_dates)} days): Rank IC={rep['rank_ic']['mean']:.4f}, t={rep['rank_ic_t_nw']:.2f}")