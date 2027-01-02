import pandas as pd
import numpy as np

def compute(data):
    """
    Compute liquidity instability factor.
    data: dict with keys 'hfq_close', 'hfq_open', 'volume', 'amount', 'tradable', 'in_csi500'
          each is a DataFrame with dates as index, instruments as columns.
    Returns: DataFrame of same shape (dates x instruments) with factor values, NaN where missing.
    """
    # Inspect data shapes (for debugging, but don't print raw rows)
    print("Data keys:", list(data.keys()))
    for k, v in data.items():
        if isinstance(v, pd.DataFrame):
            print(f"{k}: shape {v.shape}, index sample {v.index[:5]}, columns sample {v.columns[:5]}")
        else:
            print(f"{k}: type {type(v)}")
    
    # Use volume
    volume = data['volume']
    # Compute rolling 5-day std and mean, skip NaN
    # We'll use pandas rolling with min_periods=3
    # Ensure index is datetime and sorted
    vol = volume.copy()
    # Compute factor
    rolling_std = vol.rolling(window=5, min_periods=3).std()
    rolling_mean = vol.rolling(window=5, min_periods=3).mean()
    factor = rolling_std / rolling_mean
    # Replace inf with NaN
    factor = factor.replace([np.inf, -np.inf], np.nan)
    # Ensure same index and columns as volume
    assert factor.index.equals(volume.index) and factor.columns.equals(volume.columns)
    return factor