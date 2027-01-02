import pandas as pd
import numpy as np
from quantevo.tools import research as qe

# Check data availability
print("Available fields in panel:")
panel = qe.load_panel()
print(panel.columns.tolist())

# Check date range
dates = panel.index.get_level_values(0).unique()
print(f"\nDate range: {dates.min()} to {dates.max()}")
print(f"Number of trading days: {len(dates)}")

# Check universe size
univ = qe.universe()
print(f"\nUniverse shape: {univ.shape}")
print(f"Average stocks per day: {univ.sum(axis=1).mean():.0f}")

# Check forward returns
fwd5 = qe.forward_return(horizon=5)
print(f"\n5-day forward returns shape: {fwd5.shape}")
print(f"Non-missing forward returns: {fwd5.notna().sum().sum():,}")

# Basic statistics of forward returns
fwd_vals = fwd5.values.flatten()
fwd_vals = fwd_vals[~np.isnan(fwd_vals)]
print(f"5-day forward return stats:")
print(f"  Mean: {fwd_vals.mean():.4%}")
print(f"  Std: {fwd_vals.std():.4%}")
print(f"  Min: {fwd_vals.min():.4%}")
print(f"  Max: {fwd_vals.max():.4%}")

# Check price data
close = qe.wide("hfq_close")
print(f"\nPrice data shape: {close.shape}")
print(f"Price coverage: {close.notna().sum().sum() / (close.shape[0] * close.shape[1]):.2%}")

# Check volume data
volume = qe.wide("volume")
print(f"\nVolume data shape: {volume.shape}")
print(f"Volume coverage: {volume.notna().sum().sum() / (volume.shape[0] * volume.shape[1]):.2%}")