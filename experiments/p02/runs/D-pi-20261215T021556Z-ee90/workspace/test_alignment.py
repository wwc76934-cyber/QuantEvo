import pandas as pd
import numpy as np

# Create a simple test to understand pct_change
test_data = pd.DataFrame({
    'date': pd.date_range('2023-01-01', periods=10),
    'price': [100, 101, 102, 103, 104, 105, 106, 107, 108, 109]
})

test_data['pct_change_5'] = test_data['price'].pct_change(5)
print("Test of pct_change(5):")
print(test_data[['date', 'price', 'pct_change_5']])
print("\nExplanation:")
print("Row 5 (index 5): price=105, pct_change_5 = (105-100)/100 = 0.05")
print("This is return from date[0] to date[5], NOT from date[5] to date[10]")
print("So pct_change(5) looks BACKWARD 5 periods, not FORWARD")

# Now test the actual data
df = pd.read_parquet("/data/panel.parquet", columns=["date", "instrument", "close", "hfq_close"])
df = df.sort_values(["instrument", "date"]).reset_index(drop=True)

# Get a sample instrument
sample_inst = df['instrument'].iloc[0]
sample = df[df['instrument'] == sample_inst].head(20).copy()
sample['ret5_backward'] = sample.groupby("instrument")["close"].pct_change(5)
sample['ret5_forward'] = sample.groupby("instrument")["close"].shift(-5) / sample["close"] - 1

print(f"\n\nSample for {sample_inst}:")
print(sample[['date', 'close', 'ret5_backward', 'ret5_forward']].head(15))