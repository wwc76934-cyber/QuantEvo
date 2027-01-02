import numpy as np
import pandas as pd

def compute(d):
    close = d["hfq_close"]
    univ = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    ret = close / close.shift(1) - 1.0
    vol60 = ret.rolling(60, min_periods=40).std()
    r = (-vol60).rank(axis=1, pct=True) - 0.5
    return r.where(univ)
