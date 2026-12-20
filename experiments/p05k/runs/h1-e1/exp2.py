import numpy as np
import pandas as pd

def compute(d):
    o = d["hfq_open"].astype("float64")
    c = d["hfq_close"].astype("float64")
    h = d["hfq_high"].astype("float64")
    l = d["hfq_low"].astype("float64")
    rng = h - l
    body = (c - o).abs() / rng.where(rng > 0)
    body = body.where(np.isfinite(body))
    raw = body.rolling(window=5, min_periods=5).mean()
    base = raw.rolling(window=60, min_periods=40).mean()
    sig = raw - base
    active = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    ret5 = c / c.shift(5) - 1.0
    mask = active & np.isfinite(sig) & np.isfinite(ret5)
    mask = mask & (mask.sum(axis=1) >= 30).values[:, None]
    S = sig.where(mask)
    R = ret5.where(mask)
    # cross-sectional OLS of S on [1, R] with intercept, per date
    valid = S.notna() & R.notna()
    n = valid.sum(axis=1)
    x = R.where(valid)
    y = S.where(valid)
    xm = x.mean(axis=1)
    ym = y.mean(axis=1)
    xc = x.sub(xm, axis=0)
    yc = y.sub(ym, axis=0)
    cov = (xc * yc).sum(axis=1)
    var = (xc * xc).sum(axis=1)
    beta = cov / var.where(var > 0)
    resid = yc - xc.mul(beta, axis=0)
    resid = resid.where(valid & (n >= 30).values[:, None])
    return resid.astype("float64")
