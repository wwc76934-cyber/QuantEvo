import pandas as pd
import numpy as np

def compute(data):
    """
    Compute trailing 10-session volatility factor.
    
    Higher trailing 10-session volatility predicts LOWER forward returns (direction = -1).
    
    Returns:
        pd.DataFrame: Float DataFrame with dates x instruments, NaN for gaps.
        Factor values are annualized population standard deviation (ddof=0) 
        of ten one-session hfq_close log returns times sqrt(252).
        Requires full window of 10 observations.
    """
    # Get the hfq_close data
    hfq_close = data['hfq_close']
    
    # Calculate log returns
    log_returns = np.log(hfq_close / hfq_close.shift(1))
    
    # Calculate rolling standard deviation with ddof=0 (population std)
    # Using 10 sessions window, min_periods=10 to require full window
    rolling_std = log_returns.rolling(window=10, min_periods=10).std(ddof=0)
    
    # Annualize by multiplying by sqrt(252)
    annualized_vol = rolling_std * np.sqrt(252)
    
    return annualized_vol