import pandas as pd
import numpy as np


def compute(data: dict) -> pd.DataFrame:
    """
    Compute factor: amount divided by its trailing 12-session arithmetic mean including today.
    Require a full 12-session window (NaN when fewer than 12 valid observations).
    """
    amount = data['amount'].copy()
    
    # For each instrument, compute rolling mean of non-NaN values
    # Use min_periods=12 to require full window
    rolling_mean = amount.rolling(window=12, min_periods=12).mean()
    
    # Compute factor: amount / rolling_mean
    # This will be NaN where rolling_mean is NaN (insufficient observations)
    factor = amount / rolling_mean
    
    return factor