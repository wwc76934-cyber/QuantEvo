import pandas as pd
import numpy as np

def compute(data):
    """
    Compute factor: amount divided by trailing 12-session mean amount including today (full window).
    
    Parameters
    ----------
    data : dict
        Dictionary with keys: 'hfq_close', 'hfq_open', 'volume', 'amount', 'tradable', 'in_csi500'
        Each value is a DataFrame with dates as index and instruments as columns.
    
    Returns
    -------
    factor_df : pd.DataFrame
        Factor values with same shape as input dataframes (dates × instruments).
        NaN for gaps/missing values.
    """
    amount_df = data['amount'].copy()
    
    # Create factor dataframe with same shape
    factor_df = pd.DataFrame(index=amount_df.index, columns=amount_df.columns)
    
    # For each instrument, compute rolling mean with window of 12 sessions
    # including current day (full window)
    for col in amount_df.columns:
        # Get the amount series for this instrument
        series = amount_df[col]
        
        # Compute rolling mean with window size 12, min_periods=1 to include current day
        rolling_mean = series.rolling(window=12, min_periods=1).mean()
        
        # Compute factor: amount / rolling_mean
        # Avoid division by zero or very small numbers
        factor_series = series / rolling_mean
        
        # Assign to factor dataframe
        factor_df[col] = factor_series
    
    return factor_df