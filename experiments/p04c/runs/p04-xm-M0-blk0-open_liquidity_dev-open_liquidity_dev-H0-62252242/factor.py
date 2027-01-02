import pandas as pd
import numpy as np

def compute(data):
    """
    Compute daily liquidity instability factor.
    
    data: dict with keys:
        - hfq_close: adjusted close prices
        - hfq_open: adjusted open prices  
        - volume: trading volume
        - amount: trading amount
        - tradable: tradable flag
        - in_csi500: CSI500 membership flag
    
    Returns: DataFrame with dates as index, instruments as columns
    """
    # Get volume data
    volume = data['volume'].copy()
    
    # Get amount data for additional liquidity information
    amount = data['amount'].copy()
    
    # Get price data for volatility calculation
    close = data['hfq_close'].copy()
    open_price = data['hfq_open'].copy()
    
    # Calculate daily returns for volatility
    returns = close.pct_change()
    
    # Calculate volume volatility (instability)
    # Use rolling standard deviation of volume relative to its trend
    volume_trend = volume.rolling(window=20, min_periods=10).mean()
    volume_vol = volume.rolling(window=5, min_periods=3).std() / (volume_trend + 1e-8)
    
    # Calculate price volatility (for comparison/incremental value)
    price_vol = returns.rolling(window=20, min_periods=10).std()
    
    # Calculate volume-to-price ratio volatility (liquidity efficiency instability)
    # This measures how efficiently volume translates into price movement
    vpr = volume / (amount + 1e-8)  # Volume per unit amount
    vpr_trend = vpr.rolling(window=20, min_periods=10).mean()
    vpr_vol = vpr.rolling(window=5, min_periods=3).std() / (vpr_trend + 1e-8)
    
    # Combine measures: volume volatility and VPR volatility
    # Both should capture different aspects of liquidity instability
    instability = volume_vol * 0.7 + vpr_vol * 0.3
    
    # Normalize by cross-sectional rank each day
    # This makes the factor more comparable across time
    def cross_sectional_rank(df):
        return df.rank(axis=1, pct=True)
    
    instability_ranked = cross_sectional_rank(instability)
    
    # Apply tradable and CSI500 filters
    tradable = data['tradable'].copy()
    in_csi500 = data['in_csi500'].copy()
    
    # Set to NaN where not tradable or not in CSI500
    mask = (tradable == 1) & (in_csi500 == 1)
    instability_ranked = instability_ranked.where(mask, np.nan)
    
    return instability_ranked