import pandas as pd
import numpy as np
from typing import Optional

def calculate_mom_20d(input_file: str = "daily_pv.h5", output_file: str = "result.h5") -> None:
    """
    Calculate 20-day price momentum factor.
    
    Factor: MOM_20D
    Formula: MOM_20D_t = (P_t - P_{t-20}) / P_{t-20} * 100
    Where P_t is the closing price on day t.
    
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
    
    # Group by instrument and calculate 20-day momentum
    # Using shift(20) to get price 20 days ago
    mom_20d = (close_series - close_series.groupby(level='instrument').shift(20)) \
               / close_series.groupby(level='instrument').shift(20) * 100
    
    # Create result DataFrame
    result_df = pd.DataFrame({'MOM_20D': mom_20d})
    
    # Save to HDF5
    result_df.to_hdf(output_file, key="data", mode='w')
    
    # Print summary
    print(f"Result DataFrame info:")
    print(f"Shape: {result_df.shape}")
    print(f"Index levels: {result_df.index.names}")
    print(f"Column name: {result_df.columns[0]}")
    print(f"Non-null count: {result_df['MOM_20D'].count()}")
    print(f"Dtype: {result_df['MOM_20D'].dtype}")

if __name__ == "__main__":
    calculate_mom_20d()