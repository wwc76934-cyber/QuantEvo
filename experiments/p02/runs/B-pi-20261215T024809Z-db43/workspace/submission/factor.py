"""
Short-term reversal factor for CSI 500 stocks.
Weighted average of 1-week to 4-week reversals.
"""

import pandas as pd
import numpy as np


def compute(data: dict) -> pd.DataFrame:
    """
    Compute short-term reversal factor.
    
    Parameters
    ----------
    data : dict
        Dictionary of wide dataframes keyed by field names.
        Must contain 'hfq_close' (back-adjusted close prices).
        
    Returns
    -------
    pd.DataFrame
        Factor values indexed by date with instrument columns.
        Higher values indicate stronger expected reversal (positive forward return).
    """
    # Get back-adjusted close prices
    prices = data["hfq_close"]
    
    # Calculate reversal factors (negative past returns)
    # 1-week (5 trading days) reversal
    rev_5d = -prices.pct_change(5, fill_method=None)
    
    # 2-week (10 trading days) reversal
    rev_10d = -prices.pct_change(10, fill_method=None)
    
    # 3-week (15 trading days) reversal
    rev_15d = -prices.pct_change(15, fill_method=None)
    
    # 4-week (20 trading days) reversal
    rev_20d = -prices.pct_change(20, fill_method=None)
    
    # Weighted combination: more weight to longer lookbacks
    # Weights: 1, 2, 3, 4 for 1w, 2w, 3w, 4w reversals
    factor = (1 * rev_5d + 2 * rev_10d + 3 * rev_15d + 4 * rev_20d) / 10
    
    return factor


# Optional: test function for development
if __name__ == "__main__":
    # For testing, you would need to load actual data
    print("Factor module loaded. Use compute(data) to calculate factor values.")
    print("Factor definition: Weighted short-term reversal (1-4 week lookback)")