import pandas as pd
import numpy as np

def calculate_REV_10D() -> None:
    """
    Calculate 10-day price reversal factor.
    
    Factor: REV_10D
    Formula: REV_10D_t = - (P_t / P_{t-10} - 1) * 100
    Where P_t is the closing price on day t.
    """
    # Load the daily price and volume data
    df = pd.read_hdf("daily_pv.h5", key="data")
    
    # Ensure the index is a MultiIndex with levels ['datetime', 'instrument']
    if not isinstance(df.index, pd.MultiIndex):
        raise ValueError("DataFrame must have a MultiIndex with levels ['datetime', 'instrument']")
    
    # Sort index for proper time-series operations
    df = df.sort_index(level=['datetime', 'instrument'])
    
    # Extract the close price column
    close_series = df['$close']
    
    # Calculate the 10-day reversal: - (close_t / close_{t-10} - 1) * 100
    # Group by instrument and shift to get price 10 days ago
    price_10d_ago = close_series.groupby(level='instrument').shift(10)
    rev_10d = - (close_series / price_10d_ago - 1) * 100
    
    # Create a DataFrame with the factor values, preserving the original MultiIndex
    result_df = pd.DataFrame({'REV_10D': rev_10d})
    
    # Save to result.h5
    result_df.to_hdf('result.h5', key='data', mode='w')
    
    # Print summary information
    print(f"Result DataFrame info:")
    print(f"Shape: {result_df.shape}")
    print(f"Index levels: {result_df.index.names}")
    print(f"Column name: {result_df.columns[0]}")
    print(f"Non-null count: {result_df['REV_10D'].count()}")
    print(f"Dtype: {result_df['REV_10D'].dtype}")

if __name__ == "__main__":
    calculate_REV_10D()