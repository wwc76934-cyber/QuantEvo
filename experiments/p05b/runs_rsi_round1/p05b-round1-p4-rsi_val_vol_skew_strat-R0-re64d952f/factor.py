import numpy as np, pandas as pd
# E6: -skew60 smoothed 30d (longer smoothing for lower turnover)
def compute(d):
    close = d["hfq_close"]
    uni = ((d["in_csi500"] == 1) & (d["tradable"] == 1)).astype(float).replace(0, np.nan)
    ret = close.pct_change(fill_method=None)
    skew = ret.rolling(60, min_periods=40).skew()
    f = (-skew).where(uni == 1)
    mu, sd = f.mean(axis=1), f.std(axis=1)
    f = f.sub(mu, axis=0).div(sd.replace(0, np.nan), axis=0)
    f = f.rolling(30, min_periods=10).mean()
    mu, sd = f.mean(axis=1), f.std(axis=1)
    f = f.sub(mu, axis=0).div(sd.replace(0, np.nan), axis=0)
    return f.where(uni == 1)
