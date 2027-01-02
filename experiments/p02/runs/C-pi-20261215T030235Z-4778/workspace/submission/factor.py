import pandas as pd
import numpy as np


def compute(data):
    """
    Compute volume turnover factor for CSI 500 universe.
    
    Factor: Relative volume turnover = current volume turnover / 60-day average - 1
    where volume turnover = volume / (float_mv / close) as proxy for shares outstanding.
    
    Rationale: High volume relative to shares outstanding indicates excessive trading
    which predicts negative returns in the next 5 days (liquidation pressure).
    
    Parameters
    ----------
    data : dict
        Dictionary of wide DataFrames (date x instrument) with keys:
        - 'hfq_close': back-adjusted close prices
        - 'volume': trading volume in shares
        - 'float_mv': float market capitalization
        
    Returns
    -------
    pd.DataFrame
        Factor values (date x instrument), NaN where not computable.
    """
    # Extract data
    close = data["hfq_close"]
    volume = data["volume"]
    float_mv = data["float_mv"]
    
    # Avoid division by zero for float_mv
    float_mv_pos = float_mv.where(float_mv > 0)
    
    # Estimate shares outstanding: float_mv / close price
    # Add small epsilon to avoid division by zero
    shares = float_mv_pos / (close + 1e-10)
    
    # Compute volume turnover: volume / estimated shares
    # Add small epsilon to denominator for stability
    volume_turnover = volume / (shares + 1e-10)
    
    # Normalize by 60-day rolling average to get relative measure
    # Use min_periods=20 to require sufficient history
    avg_turnover = volume_turnover.rolling(window=60, min_periods=20).mean()
    
    # Relative volume turnover: current / average - 1
    rel_turnover = volume_turnover / avg_turnover - 1.0
    
    # The factor should be negative: high relative turnover predicts lower returns
    # So we return -rel_turnover to get the right sign for ranking
    # (higher factor value = higher expected return)
    factor = -rel_turnover
    
    return factor