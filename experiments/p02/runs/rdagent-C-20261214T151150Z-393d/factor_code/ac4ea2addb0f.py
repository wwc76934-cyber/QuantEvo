import pandas as pd
import numpy as np

def calculate_PRICE_TO_HIGH_5D():
    # Load data
    df = pd.read_hdf('daily_pv.h5', key='data')
    
    # Ensure the index is a MultiIndex with levels ['datetime', 'instrument']
    if not isinstance(df.index, pd.MultiIndex):
        df = df.reset_index()
        df = df.set_index(['datetime', 'instrument'])
    
    # Sort index for proper rolling operations
    df = df.sort_index(level=['instrument', 'datetime'])
    
    # Extract necessary columns
    close_series = df['$close']
    high_series = df['$high']
    
    # Group by instrument to apply rolling operations per instrument
    def compute_factor(group):
        # Rolling window of 5 days for high
        max_high = group['$high'].rolling(window=5, min_periods=5).max()
        # Compute factor: close_t / max_high_{t-4:t}
        factor = group['$close'] / max_high
        return factor
    
    # Apply the computation per instrument
    factor_series = df.groupby(level='instrument', group_keys=False).apply(compute_factor)
    
    # Align the index with the original dataframe's index
    factor_series = factor_series.reindex(df.index)
    
    # Create result DataFrame with factor name as column
    result_df = pd.DataFrame({'PRICE_TO_HIGH_5D': factor_series})
    
    # Save to HDF5 file
    result_df.to_hdf('result.h5', key='data', mode='w')
    
    # Print summary information
    print(result_df.info())
    print("\nFirst few rows:")
    print(result_df.head())

if __name__ == '__main__':
    calculate_PRICE_TO_HIGH_5D()