"""Factor: amount divided by its trailing 12-session arithmetic mean including today.

Require a full 12-session window (NaN when fewer than 12 valid observations).
"""
import numpy as np
import pandas as pd


def compute(data: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Compute factor values for each date-instrument pair.
    
    Parameters
    ----------
    data : dict
        Dictionary containing wide DataFrames:
        - hfq_close: adjusted close prices
        - hfq_open: adjusted open prices  
        - volume: trading volume
        - amount: trading amount (turnover)
        - tradable: tradable flag
        - in_csi500: CSI 500 membership flag
        
    Returns
    -------
    pd.DataFrame
        Factor values with same index (dates) and columns (instruments) as input.
        NaN for gaps where factor cannot be computed.
    """
    amount = data['amount'].copy()
    
    # Compute rolling mean with min_periods=12 to require full window
    # Using rolling with window=12 and min_periods=12 ensures NaN when <12 observations
    rolling_mean = amount.rolling(window=12, min_periods=12).mean()
    
    # Compute factor: amount / rolling_mean
    factor = amount / rolling_mean
    
    # Ensure same shape and dtype
    factor = factor.reindex_like(amount).astype(np.float64)
    
    return factor