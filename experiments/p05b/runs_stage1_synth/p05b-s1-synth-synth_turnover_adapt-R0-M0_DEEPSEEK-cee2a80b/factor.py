import pandas as pd
import numpy as np

def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """
    Compute composite factor: short-term reversal (-ret3) combined with low turnover.
    
    Parameters
    ----------
    d : dict[str, pd.DataFrame]
        Dictionary where each key is a field name and value is a 
        dates x stocks DataFrame.
    
    Returns
    -------
    pd.DataFrame
        Factor values (dates x stocks). NaN for inactive cells.
    """
    # Get price data for reversal
    close = d['hfq_close']
    
    # Compute 3-day returns: close[t]/close[t-3] - 1
    ret3 = close / close.shift(3) - 1
    
    # Short-term reversal factor: -ret3 (negative of 3-day return)
    reversal = -ret3
    
    # Compute low turnover signal: negative of 60-day turnover
    # Using rolling mean of daily turnover rate
    turn = d['turn']
    low_turn = -turn.rolling(window=60, min_periods=20).mean()
    
    # Combine signals using equal weights
    # First, rank each signal cross-sectionally
    def rank_cross_section(df):
        # Rank within each date, handling NaN
        ranks = df.rank(axis=1, method='average', na_option='keep')
        # Normalize to [-0.5, 0.5]
        n_stocks = df.notna().sum(axis=1)
        normalized = (ranks - 1) / (n_stocks - 1).replace(0, np.nan).values[:, None] - 0.5
        return normalized
    
    reversal_rank = rank_cross_section(reversal)
    low_turn_rank = rank_cross_section(low_turn)
    
    # Composite factor: average of ranked signals
    composite = 0.5 * reversal_rank + 0.5 * low_turn_rank
    
    # Mask to active universe
    tradable = d['tradable']
    in_csi500 = d['in_csi500']
    active_mask = (tradable == 1) & (in_csi500 == 1)
    
    # Set factor values to NaN for inactive stocks
    composite = composite.where(active_mask, np.nan)
    
    return composite