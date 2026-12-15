import pandas as pd
import numpy as np
from typing import Optional

def calculate_VOL_5D(input_file: str = "daily_pv.h5", output_file: str = "result.h5") -> None:
    """
    Calculate 5-day price volatility factor.
    
    Factor: VOL_5D
    Formula: VOL_5D_t = sqrt((1/4) * Σ_{i=0}^{4} (r_{t-i} - r̄)^2) * 100
    Where r_{t-i} is the daily return on day t-i, and r̄ is the mean of daily returns over the past 5 days.
    
    Parameters:
    -----------
    input_file : str
        Path to the input HDF5 file containing price data.
    output_file : str
        Path to the output HDF5 file where the factor values will be saved.
    """
    # Load data
    df = pd.read_hdf(input_file, key="data")
    
    # Ensure the index is in the correct order: datetime, instrument
    if not isinstance(df.index, pd.MultiIndex):
        raise ValueError("DataFrame must have a MultiIndex with levels ['datetime', 'instrument']")
    
    # Sort index for proper time-series operations
    df = df.sort_index(level=['datetime', 'instrument'])
    
    # Extract close prices
    close_series = df['$close']
    
    # Calculate daily returns: r_t = (close_t - close_{t-1}) / close_{t-1}
    daily_returns = close_series.groupby(level='instrument').pct_change()
    
    # Calculate 5-day rolling standard deviation with ddof=1 (sample standard deviation)
    # This gives: sqrt(Σ(r - r̄)^2 / (n-1)) where n=5, so denominator is 4
    # Multiply by 100 to get percentage
    vol_5d = (
        daily_returns
        .groupby(level='instrument')
        .rolling(window=5, min_periods=5)
        .std(ddof=1)
        .mul(100)
    )
    
    # Reset the index to flatten the MultiIndex
    vol_5d = vol_5d.reset_index(level=0, drop=True)
    
    # The result now has a single-level index (datetime) with instrument as a column
    # We need to reconstruct the original MultiIndex
    # First, create a DataFrame with the same index as the original close_series
    result_df = pd.DataFrame({'VOL_5D': vol_5d}, index=close_series.index)
    
    # Drop rows where VOL_5D is NaN (due to min_periods=5)
    result_df = result_df.dropna()
    
    # Ensure the index is sorted
    result_df = result_df.sort_index()
    
    # Save to HDF5
    result_df.to_hdf(output_file, key="data", mode='w')
    
    # Print summary
    print(f"Result DataFrame info:")
    print(f"Shape: {result_df.shape}")
    print(f"Index levels: {result_df.index.names}")
    print(f"Column name: {result_df.columns[0]}")
    print(f"Non-null count: {result_df['VOL_5D'].count()}")
    print(f"Dtype: {result_df['VOL_5D'].dtype}")

if __name__ == "__main__":
    calculate_VOL_5D()