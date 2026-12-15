import pandas as pd
import numpy as np

def compute(data):
    """
    Compute factor: amount divided by trailing 12-session mean amount including today.
    
    Parameters
    ----------
    data : dict
        Dictionary containing wide DataFrames:
        - hfq_open: open prices
        - hfq_close: close prices  
        - volume: trading volume
        - amount: traded value (amount)
        - tradable: tradable flag (1 for tradable)
        - in_csi500: CSI500 membership flag (1 for member)
    
    Returns
    -------
    pd.DataFrame
        Factor values with same shape as input frames (dates x instruments).
        NaN for gaps where instrument is not tradable or not in CSI500.
    """
    # Extract the amount DataFrame
    amount_df = data['amount'].copy()
    
    # Get tradable and CSI500 masks
    tradable_mask = data['tradable'] == 1
    csi500_mask = data['in_csi500'] == 1
    
    # Combined mask: only include if tradable AND in CSI500
    valid_mask = tradable_mask & csi500_mask
    
    # Initialize result DataFrame with NaN
    factor_df = pd.DataFrame(np.nan, 
                            index=amount_df.index, 
                            columns=amount_df.columns)
    
    # For each instrument, compute rolling mean with window of 12 sessions
    # Including today in the window (min_periods=1 to handle early dates)
    rolling_mean = amount_df.rolling(window=12, min_periods=1).mean()
    
    # Compute factor: amount / trailing 12-session mean (including today)
    # Avoid division by zero or very small numbers
    factor_values = amount_df / rolling_mean
    
    # Apply mask: only set factor values where instrument is valid (tradable & in CSI500)
    factor_df[valid_mask] = factor_values[valid_mask]
    
    return factor_df