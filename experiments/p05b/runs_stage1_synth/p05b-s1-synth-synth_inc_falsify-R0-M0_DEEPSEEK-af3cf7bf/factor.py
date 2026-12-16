import pandas as pd
import numpy as np

def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """
    Compute residualized 20-day volume surge factor.
    
    Factor definition: Cross-sectional residuals of log volume surge 
    after controlling for low_turn60 and vol10.
    
    Steps:
    1. Compute log volume surge: log(volume / 20d_avg_volume)
    2. Compute low_turn60: 60-day minimum of daily turnover
    3. Compute vol10: 10-day return volatility
    4. For each date, run cross-sectional OLS: 
       log_volume_surge ~ low_turn60 + vol10
    5. Use residuals as factor
    
    Parameters
    ----------
    d : dict[str, pd.DataFrame]
        Dictionary where each key is a field name and value is a DataFrame
        of shape (dates, stocks).
    
    Returns
    -------
    pd.DataFrame
        Factor values of shape (dates, stocks). Inactive stocks (tradable != 1
        or in_csi500 != 1) should be NaN.
    """
    # Extract necessary data
    volume = d['volume']
    turn = d['turn']  # daily turnover rate (%)
    tradable = d['tradable']
    in_csi500 = d['in_csi500']
    close = d['hfq_close']
    
    # Create mask for active universe
    active_mask = (tradable == 1) & (in_csi500 == 1)
    
    # Compute log volume surge
    vol_20d_avg = volume.rolling(window=20, min_periods=10).mean()
    epsilon = 1e-8
    log_volume_surge = np.log(volume / (vol_20d_avg + epsilon))
    
    # Compute low_turn60: 60-day minimum turnover
    low_turn60 = turn.rolling(window=60, min_periods=30).min()
    
    # Compute vol10: 10-day return volatility
    returns = close.pct_change()
    vol10 = returns.rolling(window=10, min_periods=5).std()
    
    # Initialize result DataFrame
    dates = volume.index
    stocks = volume.columns
    factor = pd.DataFrame(np.nan, index=dates, columns=stocks)
    
    # For each date, compute cross-sectional residuals
    for i, date in enumerate(dates):
        # Get cross-sectional data for this date
        y = log_volume_surge.iloc[i]  # log volume surge
        x1 = low_turn60.iloc[i]       # low_turn60
        x2 = vol10.iloc[i]            # vol10
        mask = active_mask.iloc[i]    # active stocks
        
        # Only proceed if we have enough active stocks
        active_idx = mask[mask].index
        if len(active_idx) < 10:  # need at least 10 stocks for regression
            continue
        
        # Prepare data for regression
        y_active = y[active_idx]
        x1_active = x1[active_idx]
        x2_active = x2[active_idx]
        
        # Create design matrix with intercept
        X = np.column_stack([np.ones_like(x1_active), x1_active, x2_active])
        
        # Check for NaN values
        valid_mask = (~np.isnan(y_active)) & (~np.isnan(x1_active)) & (~np.isnan(x2_active))
        if valid_mask.sum() < 10:
            continue
        
        y_clean = y_active[valid_mask]
        X_clean = X[valid_mask]
        
        # Solve OLS: y = Xβ + ε
        try:
            # Using numpy.linalg.lstsq for stability
            beta, residuals, rank, s = np.linalg.lstsq(X_clean, y_clean, rcond=None)
            # Compute predictions and residuals
            y_pred = X_clean @ beta
            resid = y_clean - y_pred
            
            # Map residuals back to original indices
            resid_series = pd.Series(np.nan, index=active_idx)
            resid_series.iloc[valid_mask] = resid
            
            # Store in factor DataFrame
            factor.loc[date, resid_series.index] = resid_series
            
        except np.linalg.LinAlgError:
            # If regression fails, skip this date
            continue
    
    # Apply active universe mask (set inactive stocks to NaN)
    factor = factor.where(active_mask, np.nan)
    
    return factor