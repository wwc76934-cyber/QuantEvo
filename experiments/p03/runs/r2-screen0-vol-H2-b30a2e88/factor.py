import numpy as np
import pandas as pd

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
        - in_csi500: CSI500 membership flag
    
    Returns
    -------
    pd.DataFrame
        Factor values with same index and columns as input data.
        NaN for gaps/inactive observations.
    """
    # Get the close prices DataFrame
    close = data['hfq_close']
    
    # Calculate log returns: log(close_t / close_{t-1})
    # Use shift(1) to align properly
    log_returns = np.log(close / close.shift(1))
    
    # Initialize result DataFrame with same shape, filled with NaN
    result = pd.DataFrame(np.nan, index=close.index, columns=close.columns)
    
    # For each instrument, calculate rolling 10-day volatility
    # We need a full window of 10 observations
    for col in close.columns:
        # Get log returns for this instrument
        col_returns = log_returns[col]
        
        # Calculate rolling standard deviation with ddof=0 (population std)
        # Using min_periods=10 to require full window
        rolling_std = col_returns.rolling(window=10, min_periods=10).std(ddof=0)
        
        # Annualize by multiplying by sqrt(252)
        annualized_vol = rolling_std * np.sqrt(252)
        
        # Store in result
        result[col] = annualized_vol
    
    return result