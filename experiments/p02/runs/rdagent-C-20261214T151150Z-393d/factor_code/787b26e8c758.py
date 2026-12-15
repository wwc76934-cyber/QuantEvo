import pandas as pd
import numpy as np
import warnings
warnings.filterwarnings('ignore')

def calculate_VOLATILITY_10D():
    # Load data
    df = pd.read_hdf('daily_pv.h5', key='data')
    
    # Ensure the index is in the correct order
    if not isinstance(df.index, pd.MultiIndex):
        raise ValueError("DataFrame must have a MultiIndex with levels ['datetime', 'instrument']")
    
    # Reset index to work with columns
    df_reset = df.reset_index()
    
    # Sort by instrument and datetime for proper rolling
    df_reset = df_reset.sort_values(['instrument', 'datetime'])
    
    # Calculate daily log returns for each instrument
    # log_return = ln(Close_t / Close_{t-1})
    df_reset['log_return'] = np.log(df_reset['$close'] / df_reset.groupby('instrument')['$close'].shift(1))
    
    # Define window size for volatility calculation (10 days)
    window_size = 10
    
    # Calculate rolling standard deviation of log returns over the past 10 days
    # Use ddof=1 for sample standard deviation (dividing by 9 as per formula)
    df_reset['VOLATILITY_10D'] = df_reset.groupby('instrument')['log_return'].rolling(window=window_size, min_periods=window_size).std(ddof=1).reset_index(level=0, drop=True)
    
    # Create result DataFrame with required columns
    result_df = df_reset[['datetime', 'instrument', 'VOLATILITY_10D']].copy()
    
    # Set the MultiIndex
    result_df.set_index(['datetime', 'instrument'], inplace=True)
    
    # Sort the index
    result_df.sort_index(inplace=True)
    
    # Save to HDF5 file
    result_df.to_hdf('result.h5', key='data', mode='w')
    
    # Print summary information
    print(result_df.info())
    print("\nFirst few rows:")
    print(result_df.head())
    print("\nLast few rows:")
    print(result_df.tail())

if __name__ == '__main__':
    calculate_VOLATILITY_10D()