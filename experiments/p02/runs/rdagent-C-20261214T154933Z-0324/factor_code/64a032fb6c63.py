import pandas as pd
import numpy as np
from typing import Optional


def calculate_VOL10() -> None:
    """
    Calculate VOL10 factor: 10-day historical volatility.
    
    Formulation:
    VOL10_{i,t} = sqrt(252/10 * sum_{k=0}^{9} (r_{i,t-k} - mean_r)^2)
    where r_{i,t-k} = ln(Close_{i,t-k}/Close_{i,t-k-1})
          mean_r = mean of r over past 10 days
          252 = annualization factor
    
    Returns:
        None (saves result to 'result.h5')
    """
    # Load data
    df = pd.read_hdf("daily_pv.h5", key="data")
    
    # Ensure proper index
    if not isinstance(df.index, pd.MultiIndex):
        raise ValueError("DataFrame must have MultiIndex with levels ['datetime', 'instrument']")
    
    # Sort index for proper time-series operations
    df = df.sort_index(level=[0, 1])
    
    # Extract close prices
    close_series = df['$close']
    
    # Calculate daily log returns: ln(Close_t / Close_{t-1})
    log_returns = np.log(close_series / close_series.groupby(level=1).shift(1))
    
    # Calculate rolling mean of log returns over 10 days
    rolling_mean = log_returns.groupby(level=1).rolling(window=10, min_periods=10).mean()
    rolling_mean.index = log_returns.index
    
    # Calculate squared deviations from mean
    squared_deviations = (log_returns - rolling_mean) ** 2
    
    # Calculate rolling sum of squared deviations over 10 days
    rolling_sum_sq = squared_deviations.groupby(level=1).rolling(window=10, min_periods=10).sum()
    rolling_sum_sq.index = squared_deviations.index
    
    # Calculate volatility: sqrt(252/10 * sum_squared_deviations)
    # Using 252 as annualization factor and 10-day window
    vol10 = np.sqrt((252.0 / 10.0) * rolling_sum_sq)
    
    # Create result DataFrame
    result_df = pd.DataFrame({'VOL10': vol10})
    
    # Remove any NaN values (where window requirements not met)
    result_df = result_df.dropna()
    
    # Save to HDF5 file
    result_df.to_hdf('result.h5', key='data', mode='w')
    
    # Print summary information
    print(f"{type(result_df)}\n")
    print(f"{result_df.info()}\n")
    print(f"First few rows:\n{result_df.head()}\n")
    print(f"Result saved to 'result.h5'")


if __name__ == "__main__":
    calculate_VOL10()