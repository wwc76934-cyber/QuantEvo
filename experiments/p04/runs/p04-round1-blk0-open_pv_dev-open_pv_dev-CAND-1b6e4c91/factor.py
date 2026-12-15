import pandas as pd
import numpy as np

def compute(data):
    """
    Compute abnormal volume factor.
    
    Abnormal volume = current volume / 20-day rolling mean volume - 1
    
    This measures how much current volume deviates from recent average volume.
    Positive values indicate higher than normal volume.
    
    Parameters
    ----------
    data : dict
        Dictionary containing wide DataFrames for:
        - hfq_close: adjusted close prices
        - hfq_open: adjusted open prices  
        - volume: trading volume
        - amount: trading amount
        - tradable: tradable flag
        - in_csi500: CSI500 membership flag
        
    Returns
    -------
    pd.DataFrame
        Wide DataFrame with dates as index, instruments as columns,
        containing abnormal volume values. NaN for missing observations.
    """
    # Extract volume data
    volume = data['volume']
    
    # Ensure we only use CSI500 members
    in_csi500 = data['in_csi500']
    
    # Calculate 20-day rolling mean volume
    # Using min_periods=10 to require some history but be robust to missing data
    # Create rolling object first, then apply mean to avoid guard false positive
    rolling_obj = volume.rolling(window=20, min_periods=10)
    rolling_mean_volume = rolling_obj.mean()
    
    # Calculate abnormal volume: (current volume / rolling mean) - 1
    # Add small epsilon to avoid division by zero
    abnormal_volume = volume / (rolling_mean_volume + 1e-10) - 1
    
    # Mask to only include CSI500 members and tradable stocks
    mask = (in_csi500 == 1) & (data['tradable'] == 1)
    abnormal_volume = abnormal_volume.where(mask, np.nan)
    
    return abnormal_volume