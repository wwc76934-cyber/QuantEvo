import pandas as pd
import numpy as np

def compute(data):
    """
    Compute 20-day price reversal factor, size-neutralized.
    
    Factor definition: Negative of past 20-day return, neutralized against log market cap.
    This captures short-term mean reversion in stock prices.
    
    Parameters
    ----------
    data : dict
        Dictionary of wide DataFrames keyed by field names.
        Expected keys: 'hfq_close', 'float_mv', 'in_csi500'
    
    Returns
    -------
    pandas.DataFrame
        Factor values indexed by date, columns are instruments.
    """
    # Extract required data
    close = data["hfq_close"]
    float_mv = data["float_mv"]
    in_csi500 = data["in_csi500"]
    
    # Create universe mask (True when stock is in CSI 500)
    universe = in_csi500.fillna(0).astype(bool)
    
    # Calculate 20-day past return
    lookback = 20
    past_return = close / close.shift(lookback) - 1.0
    
    # Reversal factor: negative past return (losers -> future winners)
    factor = -past_return
    
    # Neutralize against log market cap
    factor_neutral = _neutralize_size(factor, float_mv, universe)
    
    return factor_neutral

def _neutralize_size(factor_df, size_df, universe_df):
    """
    Neutralize factor against size cross-sectionally each day.
    
    For each date, regress factor on log(size) and take the residuals.
    This removes the size component from the factor.
    """
    neutralized = factor_df.copy()
    
    # Use log market cap (more normally distributed)
    log_size = np.log(size_df.where(size_df > 0))
    
    for date in factor_df.index:
        if date in log_size.index:
            f_vals = factor_df.loc[date]
            s_vals = log_size.loc[date]
            mask = universe_df.loc[date] & f_vals.notna() & s_vals.notna()
            
            if mask.sum() > 10:  # Need enough stocks for regression
                f_masked = f_vals[mask].values
                s_masked = s_vals[mask].values
                
                # Simple OLS: factor = a + b*size + residual
                X = np.column_stack([np.ones(len(s_masked)), s_masked])
                try:
                    beta = np.linalg.lstsq(X, f_masked, rcond=None)[0]
                    predicted = X @ beta
                    residual = f_masked - predicted
                    
                    # Put residuals back into factor frame
                    neutral_series = pd.Series(np.nan, index=f_vals.index)
                    neutral_series[mask] = residual
                    neutralized.loc[date] = neutral_series
                except np.linalg.LinAlgError:
                    # If regression fails, keep original values
                    pass
    
    return neutralized