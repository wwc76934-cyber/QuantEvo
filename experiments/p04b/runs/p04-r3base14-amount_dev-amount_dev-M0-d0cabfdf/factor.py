import pandas as pd
import numpy as np

def compute(data):
    """
    Compute factor: amount divided by its trailing 12-session arithmetic mean including today.
    Require a full 12-session window (NaN when fewer than 12 valid observations).
    """
    amount = data['amount']  # DataFrame dates x instruments
    in_csi500 = data['in_csi500']  # 1.0 for member, NaN otherwise
    tradable = data['tradable']   # 1.0 for tradable, NaN otherwise
    
    # Compute rolling mean with window=12, min_periods=12, axis=0 (over dates)
    rolling_mean = amount.rolling(window=12, min_periods=12).mean()
    factor = amount / rolling_mean
    
    # Mask out non-CSI500 and non-tradable observations
    mask = in_csi500.notna() & tradable.notna()
    factor = factor.where(mask, np.nan)
    
    # Ensure factor has same index and columns as amount
    factor = pd.DataFrame(factor, index=amount.index, columns=amount.columns)
    return factor