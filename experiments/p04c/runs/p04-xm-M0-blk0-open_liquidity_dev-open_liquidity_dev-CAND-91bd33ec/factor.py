import pandas as pd
import numpy as np

def compute(data):
    """
    Ultra-simple liquidity instability measure for debugging.
    """
    # Extract volume data
    volume = data['volume']
    
    # Get dates and instruments
    dates = volume.index
    instruments = volume.columns
    
    # Create a simple factor: day-over-day absolute log change in volume
    log_volume = np.log(volume.where(volume > 0, np.nan))
    factor = log_volume.diff().abs()
    
    # Only for tradable CSI500 stocks
    tradable_mask = data['tradable'].fillna(False)
    csi500_mask = data['in_csi500'].fillna(False)
    valid_mask = tradable_mask & csi500_mask
    
    # Apply mask
    factor = factor.where(valid_mask)
    
    return factor