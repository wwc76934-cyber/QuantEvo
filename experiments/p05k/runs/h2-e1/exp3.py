import numpy as np
import pandas as pd

def compute(d):
    close = d['hfq_close'].astype('float64')
    high = d['hfq_high'].astype('float64')
    low = d['hfq_low'].astype('float64')
    active = (d['in_csi500'] == 1) & (d['tradable'] == 1)
    rng = high - low
    loc = ((close - low) / rng.where(rng > 0) - 0.5).where(active)
    F = loc.rolling(5, min_periods=5).mean()
    ret5 = close.pct_change(5, fill_method=None)
    mask = active & np.isfinite(F) & np.isfinite(ret5)
    F = F.where(mask)
    F = F.where(F.notna().sum(axis=1) >= 30, other=np.nan)
    # challenge: per-date OLS residual of F on [1, ret5]
    X = ret5.where(mask)
    Y = F
    n = X.notna().sum(axis=1)
    xm = X.mean(axis=1)
    ym = Y.mean(axis=1)
    dx = X.sub(xm, axis=0)
    dy = Y.sub(ym, axis=0)
    sxx = (dx * dx).sum(axis=1)
    sxy = (dx * dy).sum(axis=1)
    b = (sxy / sxx.where(sxx > 0)).where(n >= 30)
    R = dy.sub(dx.mul(b, axis=0), axis=0)
    R = R.where(mask & (n >= 30).to_numpy()[:, None])
    return R.astype('float64')
