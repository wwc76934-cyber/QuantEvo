"""Corrected volume surge factor."""
import json
import os

import numpy as np
import pandas as pd

DATA = os.environ.get("QE_DATA", "/data")
df = pd.read_parquet(f"{DATA}/panel.parquet", columns=["date", "instrument", "hfq_close", "volume", "in_csi500"])
df = df.sort_values(["instrument", "date"]).reset_index(drop=True)

# Keep only CSI 500 stocks
df = df[df['in_csi500'] == 1].copy()

# Factor: volume surge at time t (uses data up to t)
df["vol_ma20"] = df.groupby("instrument")["volume"].rolling(20).mean().reset_index(0, drop=True)
df["surge"] = df["volume"] / df["vol_ma20"]

# Forward 5-day return (from t to t+5)
df["ret5_forward"] = df.groupby("instrument")["hfq_close"].shift(-5) / df["hfq_close"] - 1

# Only keep rows where we have both factor and forward return
df = df.dropna(subset=["surge", "ret5_forward"])

# Calculate rank IC
ic = (df.groupby("date")[["surge", "ret5_forward"]]
        .apply(lambda g: g["surge"].rank().corr(g["ret5_forward"].rank()))
        .dropna())

out = {
    "rank_ic_mean": float(ic.mean()),
    "rank_ic_t": float(ic.mean() / ic.std() * np.sqrt(len(ic))),
    "n_dates": int(len(ic)),
    "n_stocks": int(df.instrument.nunique())
}
print(json.dumps(out, indent=2))