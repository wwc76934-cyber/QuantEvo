import pandas as pd
import numpy as np


def calculate_MOM5():
    """
    Calculate 5-day momentum factor (MOM5).
    
    Formula: MOM5_{i,t} = (Close_{i,t} - Close_{i,t-5}) / Close_{i,t-5} * 100
    
    Returns:
        pandas.DataFrame: DataFrame with MultiIndex (datetime, instrument) and
        a single column 'MOM5' containing the factor values.
    """
    # Load data
    df = pd.read_hdf("daily_pv.h5", key="data")
    
    # Ensure the index is sorted
    df = df.sort_index()
    
    # Extract closing prices
    close_series = df['$close']
    
    # Group by instrument and calculate 5-day momentum
    # Shift by 5 periods to get Close_{i,t-5}
    close_lag5 = close_series.groupby(level='instrument').shift(5)
    
    # Calculate momentum: (Close_t - Close_{t-5}) / Close_{t-5} * 100
    mom5 = ((close_series - close_lag5) / close_lag5) * 100
    
    # Create result DataFrame
    result = pd.DataFrame({'MOM5': mom5})
    
    # Drop NaN values (where lag 5 is not available)
    result = result.dropna()
    
    # Save to HDF5 file
    result.to_hdf("result.h5", key="data")
    
    return result


if __name__ == "__main__":
    result_df = calculate_MOM5()
    print(result_df.info())
    print("\nFirst few rows:")
    print(result_df.head())
