import numpy as np
import pandas as pd

STRATEGY = {"top_k": 50, "frequency": "biweekly"}

W = 20


def compute(d):
    # Challenge / falsification control: plain 20-day close-to-close cumulative
    # log return C = I + O (the overnight/intraday split removed).
    c = d["hfq_close"].astype("float64")
    mask = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    mask = mask.fillna(False).astype(bool)

    r = np.log(c / c.shift(1))
    r = r.where(mask)
    C = r.rolling(W, min_periods=W).sum()
    C = C.where(mask)
    C = C.replace([np.inf, -np.inf], np.nan)
    return C.astype("float64")
