import pandas as pd
import numpy as np

def compute(data):
    """
    Compute factor signal based on price momentum with declining volume.
    Hypothesis: Stocks with positive price momentum but DECLINING volume
    may continue to outperform due to steady accumulation without excessive attention.
    
    Parameters
    ----------
    data : dict
        Dictionary containing wide DataFrames:
        - hfq_close: adjusted close prices
        - hfq_open: adjusted open prices  
        - volume: trading volume
        - amount: trading amount
        - tradable: tradable flag
        - in_csi500: CSI500 membership flag
        
    Returns
    -------
    pd.DataFrame
        Factor signal with same index (dates) and columns (instruments) as inputs.
        NaN for gaps/inactive observations.
    """
    # Extract dataframes
    close = data['hfq_close']
    volume = data['volume']
    
    # Ensure we have the same index and columns
    dates = close.index
    instruments = close.columns
    
    # Initialize result with NaN
    factor = pd.DataFrame(np.nan, index=dates, columns=instruments)
    
    # Calculate 5-day price momentum
    price_momentum = close.pct_change(periods=5, fill_method=None)
    
    # Calculate volume trend: 5-day volume change (negative means declining)
    log_volume = np.log(volume.replace(0, np.nan))
    volume_trend = log_volume.diff(periods=5)
    
    # Combine signals: price momentum × (-volume_trend)
    # Negative volume trend (declining volume) gets positive weight
    # Only compute where both signals are available
    mask = price_momentum.notna() & volume_trend.notna()
    
    # Normalize each signal cross-sectionally (daily z-score)
    for date in dates[5:]:  # Skip first 5 days for rolling calculations
        date_mask = mask.loc[date]
        if date_mask.sum() < 10:  # Need minimum number of stocks
            continue
            
        # Get valid instruments for this date
        valid_instruments = date_mask[date_mask].index
        
        # Normalize price momentum
        pm_vals = price_momentum.loc[date, valid_instruments]
        pm_norm = (pm_vals - pm_vals.mean()) / pm_vals.std()
        
        # Normalize volume trend (negative for declining volume)
        vt_vals = -volume_trend.loc[date, valid_instruments]  # Negative sign
        vt_norm = (vt_vals - vt_vals.mean()) / vt_vals.std()
        
        # Combined signal: price momentum × (-volume trend)
        # Positive when price up AND volume declining
        combined = pm_norm * vt_norm
        
        # Store in factor dataframe
        factor.loc[date, valid_instruments] = combined
    
    return factor