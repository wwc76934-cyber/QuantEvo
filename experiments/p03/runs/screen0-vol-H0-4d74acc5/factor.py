import pandas as pd
import numpy as np

def compute(data):
    """
    Compute trailing 10-session volatility factor.
    
    Parameters
    ----------
    data : dict
        Dictionary of wide DataFrames with keys:
        - hfq_close: forward-adjusted close prices
        - hfq_open: forward-adjusted open prices  
        - volume: trading volume
        - amount: trading amount
        - tradable: tradable flag (1/0)
        - in_csi500: CSI500 membership flag (1/0)
        
    Returns
    -------
    pd.DataFrame
        Factor values with same index (dates) and columns (instruments) as input.
        NaN for gaps/inactive observations.
    """
    # Extract the close price DataFrame
    close = data['hfq_close']
    
    # Calculate log returns
    log_returns = np.log(close / close.shift(1))
    
    # Initialize factor DataFrame with same shape as close, filled with NaN
    factor = pd.DataFrame(np.nan, index=close.index, columns=close.columns)
    
    # Calculate trailing 10-session volatility for each instrument
    # Using population standard deviation (ddof=0) of 10 one-session log returns
    # Annualized by multiplying by sqrt(252)
    window = 10
    
    for col in close.columns:
        # Get log returns for this instrument
        inst_returns = log_returns[col]
        
        # Calculate rolling standard deviation with full window requirement
        # Using ddof=0 for population standard deviation
        rolling_std = inst_returns.rolling(window=window, min_periods=window).std(ddof=0)
        
        # Annualize by multiplying by sqrt(252)
        annualized_vol = rolling_std * np.sqrt(252)
        
        # Assign to factor DataFrame
        factor[col] = annualized_vol
    
    return factor