import numpy as np
import pandas as pd

def compute(d):
    close = d["hfq_close"].astype("float64")
    active = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    roll_max = close.rolling(60, min_periods=60).max()
    dd60 = close / roll_max - 1.0
    ret5 = close.pct_change(5, fill_method=None)
    mask = active & np.isfinite(dd60) & np.isfinite(ret5)
    mask = mask & (mask.sum(axis=1) >= 30).to_numpy()[:, None]
    sig = dd60.where(mask)
    return sig.astype("float64")
