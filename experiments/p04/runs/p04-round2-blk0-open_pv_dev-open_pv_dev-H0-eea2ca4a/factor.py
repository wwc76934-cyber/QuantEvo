import pandas as pd
import numpy as np

def compute(data):
    """
    Compute volume-adjusted price momentum factor.
    
    Signal: price_change * volume_change (interaction term)
    where:
      price_change = close_t / close_{t-1} - 1
      volume_change = volume_t / volume_{t-1} - 1
    
    Only computed for stocks that are tradable and in CSI500.
    Returns NaN for gaps.
    """
    # Extract data
    close = data['hfq_close']
    volume = data['volume']
    tradable = data['tradable']
    in_csi500 = data['in_csi500']
    
    # Create mask for valid observations (tradable and in CSI500)
    mask = (tradable == 1) & (in_csi500 == 1)
    
    # Calculate daily price returns (close-to-close)
    price_returns = close.pct_change()
    
    # Calculate daily volume changes
    volume_changes = volume.pct_change()
    
    # Compute interaction signal: price_change * volume_change
    signal = price_returns * volume_changes
    
    # Apply mask: set to NaN where not tradable or not in CSI500
    signal = signal.where(mask, np.nan)
    
    return signal