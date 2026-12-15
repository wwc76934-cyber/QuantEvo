import pandas as pd
import numpy as np

def compute(data):
    """
    Compute factor: annualized population standard deviation (ddof=0) 
    of ten one-session hfq_close log returns times sqrt(252).
    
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
        Factor values with same shape as input data, NaN for gaps
    """
    # Get the close price DataFrame
    close = data['hfq_close']
    
    # Calculate log returns
    log_returns = np.log(close / close.shift(1))
    
    # Initialize result DataFrame with same shape as input, filled with NaN
    factor = pd.DataFrame(np.nan, index=close.index, columns=close.columns)
    
    # Calculate rolling 10-session population standard deviation (ddof=0)
    # Population std uses ddof=0, sample std uses ddof=1
    rolling_std = log_returns.rolling(window=10, min_periods=10).std(ddof=0)
    
    # Annualize: multiply by sqrt(252) trading days per year
    factor = rolling_std * np.sqrt(252)
    
    return factor