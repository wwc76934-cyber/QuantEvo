import pandas as pd
import numpy as np
from typing import Optional

def calculate_REV_5D_RANGE(input_file: str = "daily_pv.h5", output_file: str = "result.h5") -> None:
    """
    Calculate 5-day price reversal factor based on high-low price range.
    
    Factor: REV_5D_RANGE
    Formula: REV_5D_RANGE_t = - (P_t / P_{t-5} - 1) * (H_t - L_t) / (1/5 * Σ_{i=0}^{4} (H_{t-i} - L_{t-i})) * 100
    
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
    
    # Extract necessary price series
    close_series = df['$close']
    high_series = df['$high']
    low_series = df['$low']
    
    # Calculate daily price range: H_t - L_t
    daily_range = high_series - low_series
    
    # Calculate 5-day average daily range for each instrument
    # Using rolling window of 5 days with min_periods=5
    avg_5d_range = (
        daily_range
        .groupby(level='instrument')
        .rolling(window=5, min_periods=5)
        .mean()
    )
    avg_5d_range = avg_5d_range.reset_index(level=0, drop=True)
    
    # Calculate 5-day cumulative return: P_t / P_{t-5} - 1
    # First, get close price 5 days ago using shift within each instrument group
    close_5d_ago = close_series.groupby(level='instrument').shift(5)
    cum_return_5d = (close_series / close_5d_ago) - 1
    
    # Calculate the ratio: current day's range / 5-day average range
    range_ratio = daily_range / avg_5d_range
    
    # Calculate the factor: -cum_return_5d * range_ratio * 100
    factor_values = -cum_return_5d * range_ratio * 100
    
    # Create result DataFrame
    result_df = pd.DataFrame({'REV_5D_RANGE': factor_values}, index=close_series.index)
    
    # Drop rows where factor value is NaN (due to missing data for 5-day window)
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
    print(f"Non-null count: {result_df['REV_5D_RANGE'].count()}")
    print(f"Dtype: {result_df['REV_5D_RANGE'].dtype}")

if __name__ == "__main__":
    calculate_REV_5D_RANGE()