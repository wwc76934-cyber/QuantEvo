import pandas as pd
import numpy as np


def calculate_VWAP5():
    # Load the data
    df = pd.read_hdf("daily_pv.h5", key="data")
    
    # Ensure the index is sorted correctly
    df = df.sort_index(level=['datetime', 'instrument'])
    
    # Extract necessary columns
    # We need: close, high, low, volume
    # The columns are named with a prefix '$' based on the description
    close = df['$close']
    high = df['$high']
    low = df['$low']
    volume = df['$volume']
    
    # Create a DataFrame for easier manipulation
    data = pd.DataFrame({
        'close': close,
        'high': high,
        'low': low,
        'volume': volume
    })
    
    # Reset index to have 'datetime' and 'instrument' as columns temporarily
    data = data.reset_index()
    
    # Group by instrument to compute rolling VWAP for each instrument
    def compute_vwap(group):
        # Compute typical price for each day: (high + low + close) / 3
        group['typical_price'] = (group['high'] + group['low'] + group['close']) / 3
        
        # Compute rolling 5-day sum of (typical_price * volume)
        group['sum_price_volume'] = group['typical_price'] * group['volume']
        group['rolling_sum_price_volume'] = group['sum_price_volume'].rolling(window=5, min_periods=5).sum()
        
        # Compute rolling 5-day sum of volume
        group['rolling_sum_volume'] = group['volume'].rolling(window=5, min_periods=5).sum()
        
        # Compute VWAP for the last 5 days (including current day)
        group['vwap_5day'] = group['rolling_sum_price_volume'] / group['rolling_sum_volume']
        
        # Compute factor: (close - vwap_5day) / close * 100
        group['VWAP5'] = (group['close'] - group['vwap_5day']) / group['close'] * 100
        
        return group
    
    # Apply the computation per instrument
    data = data.groupby('instrument', group_keys=False).apply(compute_vwap)
    
    # Set index back to MultiIndex ['datetime', 'instrument']
    data.set_index(['datetime', 'instrument'], inplace=True)
    
    # Select only the factor column
    result = data[['VWAP5']]
    
    # Save to HDF5 file
    result.to_hdf('result.h5', key='data', mode='w')
    
    # Print summary for verification
    print(result.info())
    print("\nFirst few rows:")
    print(result.head())


if __name__ == "__main__":
    calculate_VWAP5()