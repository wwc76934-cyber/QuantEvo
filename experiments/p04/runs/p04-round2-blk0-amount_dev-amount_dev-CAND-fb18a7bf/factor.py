import pandas as pd
import numpy as np

def compute(data: dict) -> pd.DataFrame:
    """
    Compute factor: amount divided by its trailing 12-session arithmetic mean including today.
    
    Parameters
    ----------
    data : dict
        Dictionary containing wide DataFrames for:
        - hfq_close: adjusted close prices
        - hfq_open: adjusted open prices  
        - volume: trading volume
        - amount: trading amount (value)
        - tradable: tradability flag
        - in_csi500: CSI 500 membership flag
    
    Returns
    -------
    pd.DataFrame
        Factor values with same index (dates) and columns (instruments) as input.
        NaN for gaps/invalid observations.
    """
    amount = data['amount']
    
    # Compute trailing 12-session mean including today
    # Using rolling window with min_periods=12 to require full window
    rolling_mean = amount.rolling(window=12, min_periods=12).mean()
    
    # Compute factor: amount / rolling_mean
    factor = amount / rolling_mean
    
    # Ensure factor has same shape and NaN positions as amount
    factor = factor.where(amount.notna())
    
    return factor