import pandas as pd
import numpy as np

def compute(data):
    """
    Compute trailing 10-session volatility factor.
    
    Parameters
    ----------
    data : dict
        Dictionary containing wide DataFrames:
        - hfq_close: adjusted close prices
        - hfq_open: adjusted open prices  
        - volume: trading volume
        - amount: trading amount
        - tradable: tradable flag
        - in_csi500: CSI500 membership flag
        
    Returns
    -------
    pd.DataFrame
        Factor values with same index (dates) and columns (instruments) as input.
        NaN for gaps/inactive observations.
    """
    # Get the close price DataFrame
    close = data['hfq_close']
    
    # Calculate log returns: log(close_t / close_{t-1})
    log_returns = np.log(close / close.shift(1))
    
    # Calculate trailing 10-session volatility (population std dev, ddof=0)
    # Using rolling window of size 10, min_periods=10 to require full window
    # Then annualize by multiplying by sqrt(252)
    volatility = log_returns.rolling(window=10, min_periods=10).std(ddof=0) * np.sqrt(252)
    
    # The hypothesis: higher volatility predicts LOWER forward returns
    # Since assigned direction is -1, we don't need to change sign
    # Higher volatility -> more negative factor value (predicts lower returns)
    factor = volatility
    
    return factor