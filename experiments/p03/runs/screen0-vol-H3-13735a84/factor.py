import pandas as pd
import numpy as np

def compute(data):
    """
    Compute 10-session volatility factor.
    
    Parameters
    ----------
    data : dict
        Dictionary of wide DataFrames with keys:
        - hfq_close: adjusted close prices
        - hfq_open: adjusted open prices  
        - volume: trading volume
        - amount: trading amount
        - tradable: tradable flag (1 if tradable)
        - in_csi500: CSI500 membership flag (1 if in index)
        
    Returns
    -------
    pandas.DataFrame
        Factor values with same shape as input data (dates × instruments).
        NaN for gaps where factor cannot be computed.
    """
    # Extract the close prices
    hfq_close = data['hfq_close']
    
    # Calculate log returns
    log_returns = np.log(hfq_close / hfq_close.shift(1))
    
    # Initialize result DataFrame with same shape and index/columns
    factor = pd.DataFrame(np.nan, index=hfq_close.index, columns=hfq_close.columns)
    
    # Calculate rolling 10-session volatility with ddof=0 (population std)
    # We need at least 10 observations for a full window
    for i in range(9, len(hfq_close)):
        # Get the window of log returns
        window = log_returns.iloc[i-9:i+1]  # 10 sessions inclusive
        
        # Calculate standard deviation with ddof=0 (population std)
        # axis=0 calculates column-wise std
        std_dev = window.std(ddof=0, axis=0)
        
        # Annualize by multiplying by sqrt(252)
        annualized_vol = std_dev * np.sqrt(252)
        
        # Assign to factor DataFrame
        factor.iloc[i] = annualized_vol
    
    # The first 9 rows will remain NaN because we need 10 sessions
    # This satisfies "require a full window"
    
    return factor