import pandas as pd
import numpy as np
from quantevo.tools import research as qe

print("=== Testing Volume-Adjusted Reversal ===")

# Get prices and volume
prices = qe.wide("hfq_close")
volume = qe.wide("volume")
daily_returns = prices.pct_change()

# Calculate dollar volume
dollar_volume = prices * volume

# Test reversal with volume adjustment
print("\n--- Volume-Adjusted Reversal ---")
for lb in [5, 10, 15, 20]:
    # Simple reversal
    reversal = -daily_returns.rolling(window=lb, min_periods=lb).sum()
    
    # Volume percentile
    avg_dollar_volume = dollar_volume.rolling(window=20, min_periods=20).mean()
    volume_rank = avg_dollar_volume.rank(axis=1, pct=True)
    
    # High volume reversal (emphasize high volume stocks)
    high_vol_factor = reversal * volume_rank
    
    rep_simple = qe.evaluate(reversal, horizon=5, start="2015-01-05", end="2023-12-29")
    rep_high_vol = qe.evaluate(high_vol_factor, horizon=5, start="2015-01-05", end="2023-12-29")
    
    print(f"\n{lb}-day reversal:")
    print(f"  Simple: Rank IC={rep_simple['rank_ic']['mean']:.4f}, t={rep_simple['rank_ic_t_nw']:.2f}")
    print(f"  High-vol weighted: Rank IC={rep_high_vol['rank_ic']['mean']:.4f}, t={rep_high_vol['rank_ic_t_nw']:.2f}")

# Check turnover
print("\n=== Turnover Analysis ===")
factor = -daily_returns.rolling(window=20, min_periods=20).sum()
rep = qe.evaluate(factor, horizon=5, start="2015-01-05", end="2023-12-29")
print(f"20-day reversal turnover: {rep['top_turnover_mean']:.2%}")

# Test with different quantiles
print("\n=== Different Quantile Sizes ===")
for n_groups in [3, 5, 10]:
    rep = qe.evaluate(factor, horizon=5, start="2015-01-05", end="2023-12-29", n_groups=n_groups)
    print(f"\n{n_groups} quantiles:")
    for q in range(1, n_groups+1):
        q_key = f"Q{q}"
        if q_key in rep['quantile_mean_return']:
            print(f"  {q_key}: {rep['quantile_mean_return'][q_key]:.4%}")
    print(f"  Long-short: {rep['long_short_mean']:.4%} (t={rep['long_short_t_nw']:.2f})")

# Test stability over time with rolling windows
print("\n=== Rolling Window Analysis (3-year windows) ===")
dates = pd.date_range(start="2015-01-05", end="2023-12-29", freq='D')
window_years = 3
window_days = window_years * 252

for start_idx in range(0, len(dates) - window_days, 252):  # Step by 1 year
    start_date = dates[start_idx].strftime('%Y-%m-%d')
    end_date = dates[start_idx + window_days].strftime('%Y-%m-%d')
    
    try:
        rep = qe.evaluate(factor, horizon=5, start=start_date, end=end_date)
        if rep['n_dates'] > 100:  # Enough data
            print(f"{start_date} to {end_date}: Rank IC={rep['rank_ic']['mean']:.4f}, t={rep['rank_ic_t_nw']:.2f}")
    except:
        continue