import pandas as pd
import pyarrow.parquet as pq
import sys

def main():
    try:
        # Read the parquet file
        print("Reading /data/panel.parquet...")
        
        # Read the file with pandas
        df = pd.read_parquet('/data/panel.parquet')
        
        # Get number of rows
        num_rows = len(df)
        print(f"Number of rows: {num_rows}")
        
        # Check the date column
        if 'date' in df.columns:
            # Convert date column to datetime if it's not already
            if not pd.api.types.is_datetime64_any_dtype(df['date']):
                df['date'] = pd.to_datetime(df['date'])
            
            # Get the last date
            last_date = df['date'].max()
            print(f"Last date: {last_date}")
            
            # Format as string
            last_date_str = str(last_date)
            
            # Also show some date statistics
            print(f"Date range: {df['date'].min()} to {last_date}")
            print(f"Unique dates: {df['date'].nunique()}")
            
            return num_rows, last_date_str
        else:
            print("Error: 'date' column not found in dataframe")
            return num_rows, None
            
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
        return None, None

if __name__ == "__main__":
    num_rows, last_date = main()
    print(f"\nFinal results:")
    print(f"Number of rows: {num_rows}")
    print(f"Last date: {last_date}")