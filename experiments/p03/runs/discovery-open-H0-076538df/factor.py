import pandas as pd
import numpy as np

def compute(data):
    """
    Compute factor signal based on volume-adjusted price momentum.
    
    Parameters
    ----------
    data : dict
        Dictionary of wide DataFrames with keys:
        - hfq_close: close prices
        - hfq_open: open prices  
        - volume: trading volume
        - amount: trading amount
        - tradable: tradable flag
        - in_csi500: CSI500 membership flag
        
    Returns
    -------
    pd.DataFrame
        Factor values with same index (dates) and columns (instruments) as input.
        NaN for gaps/missing values.
    """
    # Extract data
    close = data['hfq_close']
    volume = data['volume']
    
    # Get dates and instruments
    dates = close.index
    instruments = close.columns
    
    # Initialize result DataFrame
    result = pd.DataFrame(index=dates, columns=instruments, dtype=float)
    
    # Compute 5-day moving averages
    close_ma5 = close.rolling(window=5, min_periods=3).mean()
    volume_ma5 = volume.rolling(window=5, min_periods=3).mean()
    
    # Compute signal: (close_t / close_ma5_t - 1) * log(volume_t / volume_ma5_t)
    price_momentum = close / close_ma5 - 1
    volume_ratio = volume / volume_ma5
    
    # Apply log transform to volume ratio (add small constant to avoid log(0))
    log_volume = np.log(volume_ratio + 1e-10)
    
    signal = price_momentum * log_volume
    
    # Copy to result, preserving NaN structure
    result[:] = signal
    
    return result