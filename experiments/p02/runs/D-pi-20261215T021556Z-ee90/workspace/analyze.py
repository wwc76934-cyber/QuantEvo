import pandas as pd
import numpy as np
import json

# Load the data
df = pd.read_parquet("/data/panel.parquet", columns=["date", "instrument", "close", "volume", "in_csi500"])
df = df.sort_values(["instrument", "date"]).reset_index(drop=True)

print("Data shape:", df.shape)
print("Date range:", df['date'].min(), 'to', df['date'].max())
print("Unique instruments:", df['instrument'].nunique())

# Check the initial filtering
counts = df.groupby("instrument").close.count()
print("\nCounts statistics:")
print("Min count:", counts.min())
print("Max count:", counts.max())
print("Mean count:", counts.mean())
print("Stocks with max count:", len(counts[counts == counts.max()]))

# Check for missing values
print("\nMissing values in volume:", df['volume'].isna().sum())
print("Zero volumes:", (df['volume'] == 0).sum())

# Check the factor calculation
df_test = df.copy()
df_test["vol_ma20"] = df_test.groupby("instrument")["volume"].rolling(20).mean().reset_index(0, drop=True)
df_test["surge"] = df_test["volume"] / df_test["vol_ma20"]

print("\nSurge statistics:")
print("Mean surge:", df_test["surge"].mean())
print("Median surge:", df_test["surge"].median())
print("Std surge:", df_test["surge"].std())
print("NaN surge:", df_test["surge"].isna().sum())
print("Infinite surge:", np.isinf(df_test["surge"]).sum())

# Check return calculation
df_test["ret5"] = df_test.groupby("instrument")["close"].pct_change(5)
df_test["ret5"] = df_test["ret5"].fillna(0)

print("\nReturn statistics:")
print("Mean ret5:", df_test["ret5"].mean())
print("Std ret5:", df_test["ret5"].std())
print("Zero ret5:", (df_test["ret5"] == 0).sum())

# Check alignment - this is critical
# The surge uses volume at time t, but ret5 uses close[t+5]/close[t] - 1
# This means surge at t predicts returns from t to t+5 (overlapping)
# But the factor should predict forward returns, not contemporaneous

# Let's check date alignment
sample_instrument = df_test['instrument'].iloc[0]
sample = df_test[df_test['instrument'] == sample_instrument].head(30)
print(f"\nSample for instrument {sample_instrument}:")
print(sample[['date', 'volume', 'vol_ma20', 'surge', 'ret5']].head(10))