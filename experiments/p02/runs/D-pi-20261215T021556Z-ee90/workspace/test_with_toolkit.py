"""Test using the proper research toolkit."""
import pandas as pd
import numpy as np
from quantevo.tools import research as qe

# Get the data in wide format
volume = qe.wide("volume")
hfq_close = qe.wide("hfq_close")
universe = qe.universe()

# Calculate factor: volume surge (volume / 20-day MA)
vol_ma20 = volume.rolling(20).mean()
surge = volume / vol_ma20

# Get forward returns (properly aligned)
fwd_ret = qe.forward_return(horizon=5)

# Align dates
common_dates = surge.index.intersection(fwd_ret.index)
surge = surge.loc[common_dates]
fwd_ret = fwd_ret.loc[common_dates]
universe = universe.loc[common_dates]

# Apply universe filter
surge = surge.where(universe)
fwd_ret = fwd_ret.where(universe)

# Calculate daily rank IC
rank_ics = []
for date in common_dates:
    s = surge.loc[date]
    r = fwd_ret.loc[date]
    valid = s.notna() & r.notna()
    if valid.sum() >= 10:  # minimum observations
        rank_ic = s[valid].rank().corr(r[valid].rank())
        rank_ics.append(rank_ic)

rank_ics = pd.Series(rank_ics, index=common_dates[:len(rank_ics)])
print(f"RankIC mean: {rank_ics.mean():.6f}")
print(f"RankIC std: {rank_ics.std():.6f}")
print(f"RankIC t: {rank_ics.mean() / rank_ics.std() * np.sqrt(len(rank_ics)):.6f}")
print(f"Number of dates: {len(rank_ics)}")
print(f"Number of stocks: {surge.notna().sum().sum() / len(common_dates):.0f}")

# Also test with qe.evaluate
print("\nUsing qe.evaluate():")
result = qe.evaluate(surge, horizon=5)
print(f"RankIC mean: {result['rank_ic_mean']:.6f}")
print(f"RankIC t (NW): {result['rank_ic_t_nw']:.6f}")
print(f"Long-short mean: {result['long_short_mean']:.6f}")