import pandas as pd
import numpy as np
from typing import Optional

def calculate_REV_5D_VOL_CONF(input_file: str = "daily_pv.h5", output_file: str = "result.h5") -> None:
    """
    Calculate 5-day volume-confirmed mean reversion factor.
    
    Factor: REV_5D_VOL_CONF
    Formula: REV_5D_VOL_CONF_t = - (P_t / P_{t-5} - 1) * (V_t / (1/5 * Σ_{i=0}^{4} V_{t-i})) * 100
    
    Parameters:
    -----------
    input_file : str
        Path to the input HDF5 file containing price and volume data.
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
    
    # Extract close prices and volume
    close_series = df['$close']
    volume_series = df['$volume']
    
    # Calculate 5-day cumulative return: (P_t / P_{t-5} - 1)
    # First, calculate the close price 5 days ago for each instrument
    close_5d_ago = close_series.groupby(level='instrument').shift(5)
    cum_return = (close_series / close_5d_ago - 1)
    
    # Calculate 5-day average volume: (1/5) * Σ_{i=0}^{4} V_{t-i}
    avg_volume_5d = (
        volume_series
        .groupby(level='instrument')
        .rolling(window=5, min_periods=5)
        .mean()
    )
    avg_volume_5d = avg_volume_5d.reset_index(level=0, drop=True)
    
    # Calculate volume ratio: V_t / avg_volume_5d
    volume_ratio = volume_series / avg_volume_5d
    
    # Calculate the factor: - cum_return * volume_ratio * 100
    factor_value = - cum_return * volume_ratio * 100
    
    # Create result DataFrame
    result_df = pd.DataFrame({'REV_5D_VOL_CONF': factor_value}, index=close_series.index)
    
    # Drop rows where factor value is NaN (due to insufficient data for 5-day lookback)
    result_df = result_df.dropna()
    
    # Ensure the index is sorted
    result_df = result_df.sort_index()
    
    # Save to HDF5
    result_df.to_hdf(output_file, key="data", mode='w')
    
    # Print summary
    print("Result DataFrame info:")
    print(f"Shape: {result_df.shape}")
    print(f"Index levels: {result_df.index.names}")
    print(f"Column name: {result_df.columns[0]}")
    print(f"Non-null count: {result_df['REV_5D_VOL_CONF'].count()}")
    print(f"Dtype: {result_df['REV_5D_VOL_CONF'].dtype}")

if __name__ == "__main__":
    calculate_REV_5D_VOL_CONF()