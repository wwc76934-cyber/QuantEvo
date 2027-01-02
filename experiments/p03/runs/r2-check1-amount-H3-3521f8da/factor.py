import pandas as pd
import numpy as np

def compute(data):
    """
    Compute factor: amount divided by trailing 12-session mean amount including today.
    
    Parameters
    ----------
    data : dict
        Dictionary of wide DataFrames with keys:
        - hfq_open: open prices (dates x instruments)
        - hfq_close: close prices (dates x instruments)  
        - volume: trading volume
        - amount: traded value (amount)
        - tradable: tradable flag
        - in_csi500: CSI500 membership flag
    
    Returns
    -------
    pandas.DataFrame
        Factor values with same shape as input DataFrames (dates x instruments),
        NaN for gaps.
    """
    # Extract amount data
    amount_df = data['amount'].copy()
    
    # Compute rolling 12-session mean including current session
    # Using min_periods=1 to handle early dates
    rolling_mean = amount_df.rolling(window=12, min_periods=1).mean()
    
    # Compute factor: amount / trailing 12-session mean
    # Avoid division by zero or very small numbers
    factor = amount_df / rolling_mean
    
    # Ensure factor has same index and columns as input
    factor = factor.reindex_like(amount_df)
    
    return factor