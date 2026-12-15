import pandas as pd
import numpy as np

def compute(data):
    """
    Compute factor: annualized population standard deviation (ddof=0) 
    of ten one-session hfq_close log returns times sqrt(252).
    Requires a full window of 10 sessions.
    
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
        Factor values with same shape as input DataFrames (dates × instruments),
        NaN for gaps/incomplete windows.
    """
    # Get the close prices DataFrame
    close_df = data['hfq_close']
    
    # Calculate log returns
    log_returns = np.log(close_df / close_df.shift(1))
    
    # Initialize factor DataFrame with NaN
    factor_df = pd.DataFrame(np.nan, index=close_df.index, columns=close_df.columns)
    
    # Calculate rolling 10-session standard deviation (population, ddof=0)
    # For each instrument, compute std over 10 sessions
    for col in close_df.columns:
        # Get log returns for this instrument
        series = log_returns[col]
        
        # Calculate rolling std with window=10, min_periods=10 (full window required)
        rolling_std = series.rolling(window=10, min_periods=10).std(ddof=0)
        
        # Annualize by multiplying by sqrt(252)
        annualized_vol = rolling_std * np.sqrt(252)
        
        # Assign to factor DataFrame
        factor_df[col] = annualized_vol
    
    return factor_df