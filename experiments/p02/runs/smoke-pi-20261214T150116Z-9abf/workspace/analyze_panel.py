import pandas as pd
import pyarrow.parquet as pq
import sys

def main():
    try:
        # Read the parquet file
        print("Reading /data/panel.parquet...")
        
        # First, let's get the schema to understand the structure
        parquet_file = pq.ParquetFile('/data/panel.parquet')
        print(f"Number of row groups: {parquet_file.num_row_groups}")
        print(f"Schema: {parquet_file.schema}")
        
        # Read the file with pandas
        df = pd.read_parquet('/data/panel.parquet')
        
        # Get number of rows
        num_rows = len(df)
        print(f"Number of rows: {num_rows}")
        
        # Check the columns to find date column
        print(f"Columns: {df.columns.tolist()}")
        
        # Look for date-related columns
        date_columns = [col for col in df.columns if 'date' in col.lower() or 'time' in col.lower()]
        print(f"Potential date columns: {date_columns}")
        
        # If we can't find date columns, show first few rows
        if not date_columns:
            print("\nFirst few rows:")
            print(df.head())
            print("\nLast few rows:")
            print(df.tail())
            
            # Try to find datetime columns by dtype
            datetime_cols = df.select_dtypes(include=['datetime64', 'datetime']).columns.tolist()
            print(f"Datetime dtype columns: {datetime_cols}")
            
            if datetime_cols:
                last_date = df[datetime_cols[0]].max()
                print(f"Last date (from {datetime_cols[0]}): {last_date}")
            else:
                # If still no date, check index
                if hasattr(df.index, 'names') and df.index.names:
                    print(f"Index names: {df.index.names}")
                elif hasattr(df.index, 'name') and df.index.name:
                    print(f"Index name: {df.index.name}")
                
                # Show index type
                print(f"Index type: {type(df.index)}")
                
                # Try to get max from index if it's datetime
                if isinstance(df.index, pd.DatetimeIndex):
                    last_date = df.index.max()
                    print(f"Last date (from DatetimeIndex): {last_date}")
                else:
                    # Last resort: get any date-like value from the data
                    for col in df.columns:
                        sample = df[col].iloc[0] if len(df) > 0 else None
                        if isinstance(sample, (pd.Timestamp, str)) and ('-' in str(sample) or '/' in str(sample)):
                            try:
                                dates = pd.to_datetime(df[col])
                                last_date = dates.max()
                                print(f"Last date (from column {col}): {last_date}")
                                break
                            except:
                                continue
        
        return num_rows, None
        
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
        return None, None

if __name__ == "__main__":
    num_rows, last_date = main()
    print(f"\nResults:")
    print(f"Number of rows: {num_rows}")
    print(f"Last date: {last_date}")