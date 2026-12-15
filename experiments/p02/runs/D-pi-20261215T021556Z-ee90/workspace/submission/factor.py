"""Volume surge factor: today's volume relative to its 20-day average."""
import pandas as pd
import numpy as np


def compute(data: dict) -> pd.DataFrame:
    """Compute volume surge factor.
    
    Parameters
    ----------
    data : dict
        Dictionary of wide frames keyed by panel field names.
        Expects 'volume' and optionally uses 'in_csi500' for universe.
    
    Returns
    -------
    pd.DataFrame
        Date x instrument factor values (volume / 20-day moving average).
    """
    volume = data["volume"]
    
    # Calculate 20-day moving average of volume
    vol_ma20 = volume.rolling(20).mean()
    
    # Volume surge factor: today's volume divided by 20-day average
    surge = volume / vol_ma20
    
    # Optional: apply CSI 500 universe filter if available
    if "in_csi500" in data:
        universe = data["in_csi500"].fillna(0).astype(bool)
        surge = surge.where(universe)
    
    return surge