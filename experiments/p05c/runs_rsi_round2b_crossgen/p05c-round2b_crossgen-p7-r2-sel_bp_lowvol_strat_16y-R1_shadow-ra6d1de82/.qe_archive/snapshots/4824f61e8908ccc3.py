import numpy as np
import pandas as pd

def compute(d):
    # Leg A: value = book-to-price rank
    pb = d["pb_mrq"]
    mask = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    bp = pb.where(mask & (pb > 0) & pb.notna())
    v = bp.rank(axis=1, pct=True)
    # Leg B: low 60d realized vol rank (direction +1)
    close = d["hfq_close"]
    ret = close / close.shift(1) - 1.0
    vol60 = ret.rolling(60, min_periods=40).std()
    lv = (-vol60).rank(axis=1, pct=True)
    f = 0.5 * v.fillna(lv) + 0.5 * lv.fillna(v)
    return f.where(mask & f.notna())
