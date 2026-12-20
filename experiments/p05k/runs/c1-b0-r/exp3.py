import numpy as np
import pandas as pd

STRATEGY = {"top_k": 50, "frequency": "biweekly"}

W = 20


def compute(d):
    o = d["hfq_open"].astype("float64")
    c = d["hfq_close"].astype("float64")
    mask = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    mask = mask.fillna(False).astype(bool)

    # overnight: open_s / close_{s-1}; intraday: close_s / open_s
    on = np.log(o / c.shift(1))
    idr = np.log(c / o)
    on = on.where(mask)
    idr = idr.where(mask)

    # require full 20-day history of both terms
    O = on.rolling(W, min_periods=W).sum()
    I = idr.rolling(W, min_periods=W).sum()
    F = I - O
    F = F.where(mask)
    F = F.replace([np.inf, -np.inf], np.nan)
    return F.astype("float64")
