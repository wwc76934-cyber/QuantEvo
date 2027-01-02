import numpy as np
import pandas as pd

def compute(d):
    o = d["hfq_open"].astype("float64")
    c = d["hfq_close"].astype("float64")
    h = d["hfq_high"].astype("float64")
    l = d["hfq_low"].astype("float64")
    rng = h - l
    body = (c - o).abs() / rng.where(rng > 0)
    body = body.where(np.isfinite(body))
    raw = body.rolling(5, min_periods=5).mean()
    base = raw.rolling(60, min_periods=40).mean()
    sig = raw - base
    active = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    ret5 = c / c.shift(5) - 1.0
    mask = active & np.isfinite(sig) & np.isfinite(ret5)
    mask = mask & (mask.sum(axis=1) >= 30).values[:, None]
    out = sig.where(mask)
    return out.astype("float64")
