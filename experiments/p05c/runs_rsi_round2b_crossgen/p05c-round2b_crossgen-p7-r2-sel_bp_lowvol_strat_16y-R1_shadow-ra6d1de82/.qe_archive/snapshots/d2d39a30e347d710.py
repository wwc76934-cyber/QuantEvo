import numpy as np
import pandas as pd

def compute(d):
    close = d["hfq_close"]
    ret = close / close.shift(1) - 1.0
    vol60 = ret.rolling(60, min_periods=40).std()
    mask = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    lv = (-vol60).rank(axis=1, pct=True)  # low vol -> high factor
    return lv.where(mask & vol60.notna())
