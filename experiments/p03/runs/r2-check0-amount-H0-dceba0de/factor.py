import pandas as pd
import numpy as np

def compute(data):
    """
    Compute factor: amount divided by trailing 12-session mean amount including today.
    
    Parameters
    ----------
    data : dict
        Dictionary with keys: 'hfq_open', 'hfq_close', 'volume', 'amount', 
        'tradable', 'in_csi500'. Each value is a wide DataFrame with dates as index
        and instruments as columns.
    
    Returns
    -------
    pd.DataFrame
        Factor values with same shape as input frames, NaN for gaps.
    """
    # Get the amount data
    amount_df = data['amount']
    
    # Create result DataFrame with same shape and index/columns
    result = pd.DataFrame(np.nan, index=amount_df.index, columns=amount_df.columns)
    
    # For each instrument, compute rolling 12-session mean including current day
    # We need to handle NaN values appropriately
    for instrument in amount_df.columns:
        # Get the series for this instrument
        series = amount_df[instrument]
        
        # Compute rolling mean with window=12, min_periods=1
        # This includes current day in the mean calculation
        rolling_mean = series.rolling(window=12, min_periods=1).mean()
        
        # Compute factor: amount / rolling_mean
        # Where rolling_mean is 0, we'll get inf, so we'll replace with NaN
        factor = series / rolling_mean
        
        # Replace inf with NaN
        factor = factor.replace([np.inf, -np.inf], np.nan)
        
        # Assign to result
        result[instrument] = factor
    
    return result