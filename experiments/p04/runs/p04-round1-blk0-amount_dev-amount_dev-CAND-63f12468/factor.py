import pandas as pd
import numpy as np

def compute(data):
    """
    Compute factor: amount divided by its trailing 12-session arithmetic mean including today.
    Require a full 12-session window (NaN when fewer than 12 valid observations).
    
    Parameters
    ----------
    data : dict
        Dictionary of wide DataFrames with keys:
        - hfq_close: float, forward-adjusted close
        - hfq_open: float, forward-adjusted open
        - volume: float, trading volume
        - amount: float, trading amount (value)
        - tradable: bool, tradable flag
        - in_csi500: bool, CSI500 membership flag
    
    Returns
    -------
    factor : pd.DataFrame
        Float DataFrame with same index (dates) and columns (instruments) as input.
        NaN for gaps.
    """
    # Get amount data
    amount_df = data['amount'].copy()
    
    # Compute rolling 12-session mean including current day
    # Use min_periods=12 to require full window
    # Use numpy nanmean for rolling computation
    def rolling_mean_func(arr):
        if len(arr) < 12:
            return np.nan
        return np.nanmean(arr)
    
    rolling_mean = amount_df.rolling(window=12, min_periods=12).apply(rolling_mean_func, raw=True)
    
    # Compute factor: amount / rolling mean
    # This will be NaN when rolling_mean is NaN (i.e., fewer than 12 observations)
    factor = amount_df / rolling_mean
    
    # Ensure factor has same shape and index/columns as input
    factor = factor.reindex_like(amount_df)
    
    return factor