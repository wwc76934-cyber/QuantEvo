import pandas as pd
import numpy as np

def compute(data):
    """
    Compute factor: amount divided by its trailing 12-session arithmetic mean including today.
    Require a full 12-session window (NaN when fewer than 12 valid observations).
    
    Parameters
    ----------
    data : dict
        Dictionary containing wide DataFrames:
        - hfq_close: adjusted close prices
        - hfq_open: adjusted open prices  
        - volume: trading volume
        - amount: trading amount (value)
        - tradable: tradable flag
        - in_csi500: CSI 500 membership flag
    
    Returns
    -------
    pd.DataFrame
        Factor values with same index (dates) and columns (instruments) as input.
        NaN for gaps/invalid observations.
    """
    # Extract amount data
    amount = data['amount'].copy()
    
    # Create rolling mean with minimum 12 valid observations
    # Using rolling window of 12, min_periods=12
    rolling_mean = amount.rolling(window=12, min_periods=12).mean()
    
    # Compute factor: amount divided by its trailing 12-session mean
    factor = amount / rolling_mean
    
    # Ensure factor has same shape as input
    factor = factor.reindex_like(amount)
    
    return factor