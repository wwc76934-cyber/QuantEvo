import numpy as np
import pandas as pd


def compute(d):
    close = d["hfq_close"].astype("float64")
    ret = close.pct_change(fill_method=None)

    # trailing 20-day window ending at t (inclusive), causal
    w = 20
    m = ret.rolling(w, min_periods=15).mean()
    sd = ret.rolling(w, min_periods=15).std(ddof=1)
    dev = ret - m
    m3 = (dev ** 3).rolling(w, min_periods=15).mean()
    skew = m3 / (sd ** 3)
    skew = skew.where(sd > 0)

    # positive factor = left-skewed (crash-prone); lottery-like stocks get low values
    factor = -skew

    mask = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    factor = factor.where(mask)
    factor = factor.replace([np.inf, -np.inf], np.nan)
    return factor.astype("float64")
