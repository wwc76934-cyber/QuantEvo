import pandas as pd
import numpy as np
import warnings
warnings.filterwarnings('ignore')

def calculate_VOLADJ_VOLATILITY_10D():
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
    df_reset['log_return'] = np.log(df_reset['$close'] / df_reset.groupby('instrument')['$close'].shift(1))
    
    # Window sizes
    vol_window = 10  # for volatility
    vol_avg_window = 30  # for volume moving average
    
    # Calculate volatility (10-day rolling standard deviation of log returns)
    df_reset['volatility'] = df_reset.groupby('instrument')['log_return'].rolling(window=vol_window, min_periods=vol_window).std(ddof=1).reset_index(level=0, drop=True)
    
    # Calculate 30-day simple moving average of volume for each instrument
    df_reset['volume_sma_30'] = df_reset.groupby('instrument')['$volume'].rolling(window=vol_avg_window, min_periods=vol_avg_window).mean().reset_index(level=0, drop=True)
    
    # Calculate volume ratio: daily volume divided by its 30-day SMA
    df_reset['volume_ratio'] = df_reset['$volume'] / df_reset['volume_sma_30']
    
    # Calculate 10-day average volume ratio
    df_reset['avg_volume_ratio_10d'] = df_reset.groupby('instrument')['volume_ratio'].rolling(window=vol_window, min_periods=vol_window).mean().reset_index(level=0, drop=True)
    
    # Calculate volume-adjusted volatility
    df_reset['VOLADJ_VOLATILITY_10D'] = df_reset['volatility'] * df_reset['avg_volume_ratio_10d']
    
    # Create result DataFrame
    result_df = df_reset[['datetime', 'instrument', 'VOLADJ_VOLATILITY_10D']].copy()
    result_df.set_index(['datetime', 'instrument'], inplace=True)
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
    calculate_VOLADJ_VOLATILITY_10D()