import pandas as pd
import numpy as np

def compute(data):
    """
    Compute factor: amount divided by its trailing 12-session arithmetic mean including today.
    Require a full 12-session window (NaN when fewer than 12 valid observations).
    
    Parameters
    ----------
    data : dict
        Dictionary containing wide DataFrames with keys:
        - 'hfq_open': open prices
        - 'hfq_close': close prices  
        - 'volume': trading volume
        - 'amount': trading amount (value)
        - 'tradable': tradable flag
        - 'in_csi500': CSI500 membership flag
        
    Returns
    -------
    pd.DataFrame
        Factor values with same index (dates) and columns (instruments) as input.
        NaN for gaps where insufficient data.
    """
    # Get amount data
    amount = data['amount'].copy()
    
    # Initialize result DataFrame with same shape, filled with NaN
    factor = pd.DataFrame(np.nan, index=amount.index, columns=amount.columns)
    
    # Compute rolling mean with minimum 12 valid observations
    # Using rolling window of 12 periods, min_periods=12
    rolling_mean = amount.rolling(window=12, min_periods=12).mean()
    
    # Compute factor: amount / rolling_mean
    # This will be NaN where rolling_mean is NaN (insufficient data)
    factor = amount / rolling_mean
    
    return factor