import pandas as pd
import numpy as np

def compute(data):
    """
    Compute trailing 10-session volatility factor.
    
    Parameters
    ----------
    data : dict
        Dictionary of wide DataFrames with keys:
        - hfq_close: adjusted close prices
        - hfq_open: adjusted open prices  
        - volume: trading volume
        - amount: trading amount
        - tradable: tradable flag
        - in_csi500: CSI 500 membership flag
    
    Returns
    -------
    pd.DataFrame
        Factor values with same index (dates) and columns (instruments) as input.
        NaN for gaps where full window not available.
    """
    # Get the close prices DataFrame
    close = data['hfq_close']
    
    # Calculate log returns
    log_returns = np.log(close / close.shift(1))
    
    # Initialize factor DataFrame with same shape as close, filled with NaN
    factor = pd.DataFrame(np.nan, index=close.index, columns=close.columns)
    
    # For each instrument, compute rolling 10-session population std (ddof=0)
    # of log returns, then annualize by multiplying by sqrt(252)
    for col in close.columns:
        # Get log returns for this instrument
        ret_series = log_returns[col]
        
        # Compute rolling 10-session population standard deviation (ddof=0)
        # Using .rolling(10).std(ddof=0) gives population std
        rolling_std = ret_series.rolling(window=10, min_periods=10).std(ddof=0)
        
        # Annualize: multiply by sqrt(252)
        annualized_vol = rolling_std * np.sqrt(252)
        
        # Assign to factor DataFrame
        factor[col] = annualized_vol
    
    return factor