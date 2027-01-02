import numpy as np, pandas as pd

def compute(d):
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
    x = sig.where(mask)
    y = ret5.where(mask)
    # per-date OLS residual of x on [1, y]
    xm = x.mean(axis=1)
    ym = y.mean(axis=1)
    dx = x.sub(xm, axis=0)
    dy = y.sub(ym, axis=0)
    b = (dx * dy).sum(axis=1) / (dy * dy).sum(axis=1)
    res = dx.sub(dy.mul(b, axis=0), axis=0)
    return res.where(mask).astype('float64')
