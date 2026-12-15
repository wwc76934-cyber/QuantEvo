import pandas as pd
import numpy as np

def calculate_CSMOM5():
    """
    Calculate 5-day cross-sectional momentum factor (CSMOM5).
    
    Formula: CSMOM5_{i,t} = Rank_{i,t} ( (Close_{i,t} - Close_{i,t-5}) / Close_{i,t-5} )
    where Rank_{i,t}(x) is the percentile rank of x for instrument i relative to all
    other instruments on day t, normalized to range [0, 1].
    
    Returns:
        pandas.DataFrame: DataFrame with MultiIndex (datetime, instrument) and
        a single column 'CSMOM5' containing the factor values.
    """
    # Load data
    df = pd.read_hdf("daily_pv.h5", key="data")
    
    # Ensure the index is sorted
    df = df.sort_index()
    
    # Extract closing prices
    close_series = df['$close']
    
    # Group by instrument and calculate 5-day lagged close
    close_lag5 = close_series.groupby(level='instrument').shift(5)
    
    # Calculate raw momentum: (Close_t - Close_{t-5}) / Close_{t-5}
    raw_mom = (close_series - close_lag5) / close_lag5
    
    # Reset index to make datetime and instrument columns for ranking
    raw_mom_df = raw_mom.reset_index()
    raw_mom_df.columns = ['datetime', 'instrument', 'raw_mom']
    
    # Group by datetime and compute percentile rank within each day
    # Percentile rank normalized to [0, 1] using method='average'
    raw_mom_df['CSMOM5'] = raw_mom_df.groupby('datetime')['raw_mom'].transform(
        lambda x: x.rank(pct=True, method='average')
    )
    
    # Set MultiIndex back
    result = raw_mom_df.set_index(['datetime', 'instrument'])[['CSMOM5']]
    
    # Drop rows where raw_mom was NaN (i.e., lag 5 not available)
    result = result.dropna()
    
    # Save to HDF5 file
    result.to_hdf("result.h5", key="data")
    
    return result

if __name__ == "__main__":
    result_df = calculate_CSMOM5()
    print(result_df.info())
    print("\nFirst few rows:")
    print(result_df.head())