import pandas as pd
import numpy as np
import warnings
warnings.filterwarnings('ignore')

def calculate_MOM_20D():
    # Read the input data
    df = pd.read_hdf("daily_pv.h5", key="data")
    
    # Ensure the dataframe is sorted by datetime and instrument for proper grouping
    df = df.sort_index(level=['datetime', 'instrument'])
    
    # Extract the close price column
    close_series = df['$close']
    
    # Group by instrument and calculate 20-day momentum
    # Using shift(19) to get price 19 days ago (20-day lookback including current day)
    mom_20d = close_series.groupby(level='instrument').transform(
        lambda x: (x / x.shift(19)) - 1
    )
    
    # Create result dataframe
    result_df = pd.DataFrame({'MOM_20D': mom_20d})
    
    # Save to HDF5 file
    result_df.to_hdf('result.h5', key='data', mode='w')
    
    # Print dataframe info for verification
    print(result_df.info())
    print("\nFirst few rows:")
    print(result_df.head())
    print("\nLast few rows:")
    print(result_df.tail())

if __name__ == "__main__":
    calculate_MOM_20D()