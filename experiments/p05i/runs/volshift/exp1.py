import numpy as np, pandas as pd

def _prep(d):
    close = d['hfq_close'].astype(float)
    lr = np.log(close / close.shift(1))
    vol5 = lr.rolling(5, min_periods=5).std(ddof=1)
    vol60 = lr.rolling(60, min_periods=60).std(ddof=1)
    sig = np.log(vol5) - np.log(vol60)
    ret5 = close / close.shift(5) - 1.0
    turn = d['turn'].astype(float)
    low_turn60 = -turn.rolling(60, min_periods=60).mean()
    vol10 = lr.rolling(10, min_periods=10).std(ddof=1)
    active = (d['in_csi500'] == 1) & (d['tradable'] == 1)
    mkt = lr.where(active).mean(axis=1)
    cov = lr.rolling(60, min_periods=60).cov(mkt)
    var = mkt.rolling(60, min_periods=60).var()
    beta = cov.div(var, axis=0)
    size = np.log(d['float_mv'].astype(float))
    ind = d['industry_id'].astype(float)
    mask = active & np.isfinite(sig) & np.isfinite(ret5) & np.isfinite(low_turn60) & np.isfinite(vol10) & np.isfinite(beta) & np.isfinite(size) & np.isfinite(ind)
    mask = mask & (mask.sum(axis=1) >= 30).values[:, None]
    return sig, ret5, mask

def compute(d):
    sig, ret5, mask = _prep(d)
    out = sig.where(mask).astype('float64')
    return out
