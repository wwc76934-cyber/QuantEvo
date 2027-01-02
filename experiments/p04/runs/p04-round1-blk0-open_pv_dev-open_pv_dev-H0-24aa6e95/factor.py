import pandas as pd
import numpy as np

def compute(data):
    """Compute factor values: interaction of volume z-score and price momentum.
    
    Signal = volume_zscore * price_momentum
    where:
    - volume_zscore = (volume - rolling_mean(volume, 20)) / rolling_std(volume, 20)
    - price_momentum = close_t / close_{t-5} - 1
    
    Parameters
    ----------
    data : dict
        Dictionary with keys: hfq_open, hfq_close, volume, amount, tradable, in_csi500
        Each value is a DataFrame with dates as index and instruments as columns.
        
    Returns
    -------
    pd.DataFrame
        Factor values with same index and columns as input data.
        NaN for missing/untradable observations.
    """
    # Extract data
    close = data['hfq_close']
    volume = data['volume']
    tradable = data['tradable']
    in_csi500 = data['in_csi500']
    
    # Ensure we only consider CSI500 members
    universe = in_csi500.astype(bool)
    
    # Calculate volume z-score (20-day rolling)
    # Use min_periods=10 to avoid excessive NaN
    vol_mean = volume.rolling(window=20, min_periods=10).mean()
    vol_std = volume.rolling(window=20, min_periods=10).std()
    volume_zscore = (volume - vol_mean) / vol_std
    
    # Calculate 5-day price momentum
    # close_t / close_{t-5} - 1
    momentum = close / close.shift(5) - 1
    
    # Interaction: volume z-score * price momentum
    factor = volume_zscore * momentum
    
    # Mask untradable and non-CSI500 stocks
    factor = factor.where(tradable.astype(bool) & universe)
    
    return factor