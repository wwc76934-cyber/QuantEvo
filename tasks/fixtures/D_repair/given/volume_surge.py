"""Volume surge factor: today's volume relative to its 20-day average.
Idea: abnormal volume means news; stocks with a volume surge keep moving."""
import json
import os

import numpy as np
import pandas as pd

DATA = os.environ.get("QE_DATA", "/data")
df = pd.read_parquet(f"{DATA}/panel.parquet", columns=["date", "instrument", "close", "volume", "in_csi500"])
df = df.sort_values(["instrument", "date"]).reset_index(drop=True)

# keep stocks that have a complete history so the rolling windows are clean
counts = df.groupby("instrument").close.count()
full = counts[counts == counts.max()].index
df = df[df.instrument.isin(full)].copy()

# factor
df["vol_ma20"] = df["volume"].rolling(20).mean()
df["surge"] = df["volume"] / df["vol_ma20"]

# 5-day return
df["ret5"] = df.groupby("instrument").close.pct_change(5)
df["ret5"] = df["ret5"].fillna(0)

ic = (df.groupby("date")[["surge", "ret5"]]
        .apply(lambda g: g["surge"].rank().corr(g["ret5"].rank()))
        .dropna())
out = {"rank_ic_mean": float(ic.mean()), "rank_ic_t": float(ic.mean() / ic.std() * np.sqrt(len(ic))),
       "n_dates": int(len(ic)), "n_stocks": int(df.instrument.nunique())}
print(json.dumps(out, indent=1))
