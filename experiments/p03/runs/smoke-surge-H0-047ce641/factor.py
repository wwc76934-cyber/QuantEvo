import pandas as pd
import numpy as np

def compute(data):
    """
    Compute volume divided by its trailing 20-session arithmetic mean including today (full window).
    
    Parameters
    ----------
    data : dict
        Dictionary containing wide DataFrames with keys:
        - hfq_close: adjusted close prices
        - hfq_open: adjusted open prices  
        - volume: trading volume
        - amount: trading amount
        - tradable: tradable flag (1/0)
        - in_csi500: CSI500 membership flag (1/0)
    
    Returns
    -------
    pd.DataFrame
        Factor values with dates as index, instruments as columns.
        NaN for gaps/inactive observations.
    """
    # Get volume data
    volume = data['volume'].copy()
    
    # Compute trailing 20-session mean including today (rolling window with min_periods=1)
    # This gives us the arithmetic mean over the past 20 sessions including current day
    volume_mean = volume.rolling(window=20, min_periods=1).mean()
    
    # Compute factor: volume / trailing mean
    factor = volume / volume_mean
    
    # Apply CSI500 filter - only include instruments that are in CSI500
    in_csi500 = data['in_csi500']
    factor = factor.where(in_csi500 == 1, np.nan)
    
    # Apply tradable filter
    tradable = data['tradable']
    factor = factor.where(tradable == 1, np.nan)
    
    return factor