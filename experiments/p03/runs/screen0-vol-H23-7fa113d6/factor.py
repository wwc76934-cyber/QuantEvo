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
        - in_csi500: CSI500 membership flag
        
    Returns
    -------
    pd.DataFrame
        Factor values with shape (dates × instruments).
        Same index and columns as input DataFrames.
        NaN for missing values.
    """
    # Get the close prices DataFrame
    close_df = data['hfq_close']
    
    # Calculate log returns: log(close_t / close_{t-1})
    log_returns = np.log(close_df / close_df.shift(1))
    
    # Calculate rolling 10-session volatility with population std (ddof=0)
    # Use min_periods=10 to require full window
    rolling_std = log_returns.rolling(window=10, min_periods=10).std(ddof=0)
    
    # Annualize by multiplying by sqrt(252)
    annualized_vol = rolling_std * np.sqrt(252)
    
    # Return the factor values
    return annualized_vol