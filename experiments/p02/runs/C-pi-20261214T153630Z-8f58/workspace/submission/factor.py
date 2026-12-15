import pandas as pd
import numpy as np

def compute(data):
    """
    Compute a daily price-volume reversal factor for CSI 500 universe.
    
    Factor: -rank(20-day price change) * rank(volume)
    Rationale: Stocks that have dropped most on high volume tend to bounce back
    in the next 5 days. Volume provides confirmation that the price move was
    actively traded, not just stale quotes.
    
    Parameters
    ----------
    data : dict
        Dictionary of wide DataFrames (date x instrument) keyed by field names.
        Expected fields: 'hfq_close', 'volume'.
        
    Returns
    -------
    pandas.DataFrame
        Factor values, date x instrument.
    """
    # Get price and volume data
    close = data['hfq_close']
    volume = data['volume']
    
    # Calculate 20-day price change (skip missing values)
    price_change = close.pct_change(periods=20, fill_method=None)
    
    # Rank price change cross-sectionally (higher rank = larger drop)
    # Use method='average' to handle ties
    price_rank = price_change.rank(axis=1, method='average', na_option='keep')
    
    # Rank volume cross-sectionally (higher rank = higher volume)
    volume_rank = volume.rank(axis=1, method='average', na_option='keep')
    
    # Combine: -price_rank * volume_rank
    # Negative price rank because we want stocks that dropped (negative price change)
    # to have positive factor values
    factor = -price_rank * volume_rank
    
    return factor