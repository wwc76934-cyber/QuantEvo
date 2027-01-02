import numpy as np
import pandas as pd


def compute(d):
    close = d["hfq_close"].astype("float64")
    mask = (d["in_csi500"] == 1) & (d["tradable"] == 1)

    r1 = close.pct_change(fill_method=None)
    mom20 = close.pct_change(20, fill_method=None)
    vol20 = r1.rolling(20, min_periods=20).std(ddof=1)

    factor = mom20 / vol20
    factor = factor.where(mask)
    factor = factor.replace([np.inf, -np.inf], np.nan)
    return factor.astype("float64")
