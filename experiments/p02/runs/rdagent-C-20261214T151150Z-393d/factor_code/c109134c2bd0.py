import pandas as pd
import numpy as np


def calculate_MOM_10D() -> None:
    """
    Calculate the 10-day momentum factor.
    
    Factor Name: MOM_10D
    Description: 10-day price momentum calculated as the percentage change in closing price over the past 10 trading days.
    Formulation: MOM_10D_t = Close_t / Close_{t-9} - 1
    Variables:
        Close_t: Closing price on day t
        Close_{t-9}: Closing price 9 days before day t (10-day lookback including current day)
    
    The factor is calculated for each instrument individually using a rolling window of 10 days.
    """
    # Load the data
    df = pd.read_hdf("daily_pv.h5", key="data")
    
    # Ensure the dataframe has the correct index structure
    if not isinstance(df.index, pd.MultiIndex):
        raise ValueError("DataFrame must have MultiIndex with levels ['datetime', 'instrument']")
    
    # Reset index to work with columns
    df_reset = df.reset_index()
    
    # Sort by instrument and datetime for proper rolling
    df_reset = df_reset.sort_values(['instrument', 'datetime'])
    
    # Calculate the 10-day momentum factor
    # We need to group by instrument to calculate rolling within each instrument
    def calculate_momentum(group):
        # Calculate Close_t / Close_{t-9} - 1
        # Using shift(9) to get Close_{t-9}
        close_series = group['$close']
        close_lag_9 = close_series.shift(9)
        
        # Calculate momentum
        momentum = close_series / close_lag_9 - 1
        
        # Create result dataframe
        result = pd.DataFrame({
            'datetime': group['datetime'],
            'instrument': group['instrument'],
            'MOM_10D': momentum
        })
        return result
    
    # Apply the calculation to each instrument group
    results = df_reset.groupby('instrument', group_keys=False).apply(calculate_momentum)
    
    # Set the MultiIndex
    results.set_index(['datetime', 'instrument'], inplace=True)
    
    # Sort the index
    results.sort_index(inplace=True)
    
    # Save to HDF5 file
    results.to_hdf('result.h5', key='data', mode='w')
    
    # Print summary information
    print(f"Factor values saved to result.h5")
    print(f"DataFrame shape: {results.shape}")
    print(f"DataFrame info:")
    print(results.info())
    

if __name__ == "__main__":
    calculate_MOM_10D()