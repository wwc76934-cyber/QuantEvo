"""Test qe.evaluate output format."""
from quantevo.tools import research as qe
import pandas as pd
import numpy as np

# Get the data in wide format
volume = qe.wide("volume")
universe = qe.universe()

# Calculate factor: volume surge (volume / 20-day MA)
vol_ma20 = volume.rolling(20).mean()
surge = volume / vol_ma20

# Apply universe filter
surge = surge.where(universe)

# Test evaluate
result = qe.evaluate(surge, horizon=5)
print("Result keys:", result.keys())
print("\nFull result:")
for k, v in result.items():
    if isinstance(v, (int, float, str, bool)):
        print(f"{k}: {v}")
    elif isinstance(v, dict):
        print(f"{k}: dict with keys {list(v.keys())}")
    elif isinstance(v, pd.DataFrame):
        print(f"{k}: DataFrame shape {v.shape}")
    else:
        print(f"{k}: {type(v)}")