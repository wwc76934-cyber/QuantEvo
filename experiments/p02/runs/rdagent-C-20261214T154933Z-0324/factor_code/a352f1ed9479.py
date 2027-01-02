import pandas as pd
import numpy as np

def calculate_REV20():
    # Load the data
    df = pd.read_hdf("daily_pv.h5", key="data")
    
    # Ensure the index is sorted correctly
    df = df.sort_index(level=['datetime', 'instrument'])
    
    # Extract necessary column: close price
    close = df['$close']
    
    # Create a DataFrame for easier manipulation
    data = pd.DataFrame({'close': close})
    
    # Reset index to have 'datetime' and 'instrument' as columns temporarily
    data = data.reset_index()
    
    # Group by instrument to compute rolling SMA for each instrument
    def compute_sma_and_rev(group):
        # Compute 20-day simple moving average of closing prices
        group['sma_20'] = group['close'].rolling(window=20, min_periods=20).mean()
        
        # Compute factor: (close - sma_20) / sma_20 * 100
        group['REV20'] = (group['close'] - group['sma_20']) / group['sma_20'] * 100
        
        return group
    
    # Apply the computation per instrument
    data = data.groupby('instrument', group_keys=False).apply(compute_sma_and_rev)
    
    # Set index back to MultiIndex ['datetime', 'instrument']
    data.set_index(['datetime', 'instrument'], inplace=True)
    
    # Select only the factor column
    result = data[['REV20']]
    
    # Save to HDF5 file
    result.to_hdf('result.h5', key='data', mode='w')
    
    # Print summary for verification
    print(result.info())
    print("\nFirst few rows:")
    print(result.head())

if __name__ == "__main__":
    calculate_REV20()