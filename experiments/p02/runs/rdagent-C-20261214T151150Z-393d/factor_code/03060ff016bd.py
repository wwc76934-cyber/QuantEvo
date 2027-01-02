import pandas as pd
import numpy as np

def calculate_VOLMOM_10D() -> None:
    """
    Calculate the 10-day volume momentum factor.
    
    Factor Name: VOLMOM_10D
    Description: 10-day volume momentum calculated as the percentage change in trading volume over the past 10 trading days.
    Formulation: VOLMOM_10D_t = Volume_t / Volume_{t-9} - 1
    Variables:
        Volume_t: Trading volume on day t
        Volume_{t-9}: Trading volume 9 days before day t (10-day lookback including current day)
    
    The factor is calculated for each instrument individually using a shift of 9 days.
    """
    # Load the data
    df = pd.read_hdf("daily_pv.h5", key="data")
    
    # Ensure the dataframe has the correct index structure
    if not isinstance(df.index, pd.MultiIndex):
        raise ValueError("DataFrame must have MultiIndex with levels ['datetime', 'instrument']")
    
    # Reset index to work with columns
    df_reset = df.reset_index()
    
    # Sort by instrument and datetime for proper grouping
    df_reset = df_reset.sort_values(['instrument', 'datetime'])
    
    # Calculate the 10-day volume momentum factor
    def calculate_vol_momentum(group):
        # Calculate Volume_t / Volume_{t-9} - 1
        volume_series = group['$volume']
        volume_lag_9 = volume_series.shift(9)  # shift by 9 to get volume from 9 days ago
        
        # Calculate volume momentum
        vol_mom = volume_series / volume_lag_9 - 1
        
        # Create result dataframe
        result = pd.DataFrame({
            'datetime': group['datetime'],
            'instrument': group['instrument'],
            'VOLMOM_10D': vol_mom
        })
        return result
    
    # Apply the calculation to each instrument group
    results = df_reset.groupby('instrument', group_keys=False).apply(calculate_vol_momentum)
    
    # Set the MultiIndex
    results.set_index(['datetime', 'instrument'], inplace=True)
    
    # Sort the index
    results.sort_index(inplace=True)
    
    # Ensure the column is float64
    results['VOLMOM_10D'] = results['VOLMOM_10D'].astype(np.float64)
    
    # Save to HDF5 file
    results.to_hdf('result.h5', key='data', mode='w')
    
    # Print summary information
    print(f"Factor values saved to result.h5")
    print(f"DataFrame shape: {results.shape}")
    print(f"DataFrame info:")
    print(results.info())

if __name__ == "__main__":
    calculate_VOLMOM_10D()