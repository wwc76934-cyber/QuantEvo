import pandas as pd
import numpy as np


def compute(data: dict) -> pd.DataFrame:
    """
    Compute volume-price interaction factor.
    
    Signal = sign(price_return) * volume_zscore
    where:
      price_return = close(t) / close(t-1) - 1
      volume_zscore = (volume(t) - rolling_mean) / rolling_std
      rolling statistics over past 20 trading days
    
    Parameters
    ----------
    data : dict
        Dictionary with keys:
        - hfq_close: DataFrame of adjusted closing prices (dates × instruments)
        - hfq_open: DataFrame of adjusted opening prices
        - volume: DataFrame of trading volumes
        - amount: DataFrame of trading amounts
        - tradable: DataFrame of tradable flags (1 if tradable)
        - in_csi500: DataFrame of CSI500 membership flags
    
    Returns
    -------
    pd.DataFrame
        Factor values with same index (dates) and columns (instruments) as input.
        NaN for missing/invalid observations.
    """
    # Extract required data
    close = data['hfq_close']
    volume = data['volume']
    tradable = data['tradable']
    
    # Ensure we only work with tradable stocks
    # Create mask where tradable == 1
    tradable_mask = tradable == 1
    
    # Calculate daily returns
    # Use pct_change to get close(t)/close(t-1) - 1
    returns = close.pct_change()
    
    # Get sign of returns: +1 for positive, -1 for negative, 0 for zero/NaN
    returns_sign = np.sign(returns)
    
    # Calculate volume z-score over rolling 20-day window
    # Use expanding min_periods to handle early dates
    volume_mean = volume.rolling(window=20, min_periods=10).mean()
    volume_std = volume.rolling(window=20, min_periods=10).std()
    
    # Avoid division by zero
    volume_std = volume_std.replace(0, np.nan)
    
    volume_zscore = (volume - volume_mean) / volume_std
    
    # Compute factor: sign(return) * volume_zscore
    factor = returns_sign * volume_zscore
    
    # Apply tradable mask: set to NaN where not tradable
    factor = factor.where(tradable_mask, np.nan)
    
    # Ensure output has same shape and indices as input
    assert factor.shape == close.shape
    assert factor.index.equals(close.index)
    assert factor.columns.equals(close.columns)
    
    return factor