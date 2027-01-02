import pandas as pd

def main():
    # Read the parquet file
    df = pd.read_parquet('/data/panel.parquet')
    
    # Get number of rows
    num_rows = len(df)
    
    # Get last date
    if 'date' in df.columns:
        if not pd.api.types.is_datetime64_any_dtype(df['date']):
            df['date'] = pd.to_datetime(df['date'])
        last_date = df['date'].max()
        last_date_str = str(last_date)
    else:
        last_date_str = "Date column not found"
    
    # Print the values
    print(f"Number of rows: {num_rows}")
    print(f"Last date: {last_date_str}")
    
    return num_rows, last_date_str

if __name__ == "__main__":
    num_rows, last_date = main()