import pandas as pd
import numpy as np
from typing import Optional

def calculate_REV_3D(input_file: str = "daily_pv.h5", output_file: str = "result.h5") -> None:
    """
    Calculate 3-day price reversal factor.
    
    Factor: REV_3D
    Formula: REV_3D_t = - (P_t / P_{t-3} - 1) * 100
    Where P_t is the closing price on day t, and P_{t-3} is the closing price 3 trading days before day t.
    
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
    
    # Calculate 3-day cumulative return: (P_t / P_{t-3} - 1)
    # Use groupby to shift per instrument
    price_ratio = close_series / close_series.groupby(level='instrument').shift(3)
    cumulative_return = price_ratio - 1
    
    # Calculate REV_3D: negative of cumulative return multiplied by 100
    rev_3d = -cumulative_return * 100
    
    # Create result DataFrame with same MultiIndex
    result_df = pd.DataFrame({'REV_3D': rev_3d}, index=close_series.index)
    
    # Drop rows where REV_3D is NaN (due to shift requiring 3 previous days)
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
    print(f"Non-null count: {result_df['REV_3D'].count()}")
    print(f"Dtype: {result_df['REV_3D'].dtype}")

if __name__ == "__main__":
    calculate_REV_3D()