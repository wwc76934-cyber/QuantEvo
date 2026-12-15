import pandas as pd
import numpy as np
from typing import Optional

def calculate_REV_10D_VOL_SCALED(input_file: str = "daily_pv.h5", output_file: str = "result.h5") -> None:
    """
    Calculate 10-day volatility-scaled mean reversion factor.
    
    Factor: REV_10D_VOL_SCALED
    Formula: REV_10D_VOL_SCALED_t = - ( (P_t / P_{t-10} - 1) / σ_{10D,t} ) * 100
    Where σ_{10D,t} is the 10-day standard deviation of daily returns (sample std, ddof=1).
    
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
    
    # Step 1: Calculate 10-day cumulative return: (P_t / P_{t-10} - 1)
    # Use shift(10) to get price 10 days ago, then compute ratio
    price_ratio = close_series / close_series.groupby(level='instrument').shift(10)
    cum_return = price_ratio - 1.0
    
    # Step 2: Calculate 10-day standard deviation of daily returns (σ_{10D,t})
    # Use rolling window of 10 days with min_periods=10, ddof=1 for sample std
    vol_10d = (
        daily_returns
        .groupby(level='instrument')
        .rolling(window=10, min_periods=10)
        .std(ddof=1)
    )
    vol_10d = vol_10d.reset_index(level=0, drop=True)
    
    # Step 3: Compute factor: - (cum_return / vol_10d) * 100
    # Avoid division by zero by setting vol_10d == 0 to NaN
    with np.errstate(divide='ignore', invalid='ignore'):
        factor = - (cum_return / vol_10d) * 100
    
    # Create result DataFrame
    result_df = pd.DataFrame({'REV_10D_VOL_SCALED': factor}, index=close_series.index)
    
    # Drop rows where factor is NaN (due to min_periods=10 or missing price data)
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
    print(f"Non-null count: {result_df['REV_10D_VOL_SCALED'].count()}")
    print(f"Dtype: {result_df['REV_10D_VOL_SCALED'].dtype}")

if __name__ == "__main__":
    calculate_REV_10D_VOL_SCALED()