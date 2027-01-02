import numpy as np
import pandas as pd


def compute(d):
    # Challenge: one-variable cross-sectional OLS residualization of the primary
    # factor (-skew of trailing 20 daily returns) against ret5 = close_t/close_{t-5}-1,
    # on the same dates and the same mask.
    close = d["hfq_close"].astype("float64")
    ret = close.pct_change(fill_method=None)

    w = 20
    m = ret.rolling(w, min_periods=15).mean()
    sd = ret.rolling(w, min_periods=15).std(ddof=1)
    dev = ret - m
    m3 = (dev ** 3).rolling(w, min_periods=15).mean()
    skew = m3 / (sd ** 3)
    skew = skew.where(sd > 0)
    primary = -skew

    ret5 = close / close.shift(5) - 1.0

    mask = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    valid = mask & primary.notna() & ret5.notna() & np.isfinite(primary) & np.isfinite(ret5)

    y = primary.where(valid)
    x = ret5.where(valid)

    # per-date cross-sectional OLS: y = a + b*x + e, residual e
    n = valid.sum(axis=1).astype("float64")
    xm = x.mean(axis=1)
    ym = y.mean(axis=1)
    xc = x.sub(xm, axis=0)
    yc = y.sub(ym, axis=0)
    sxx = (xc * xc).sum(axis=1)
    sxy = (xc * yc).sum(axis=1)
    b = sxy / sxx.where(sxx > 0)
    resid = yc - xc.mul(b, axis=0)
    resid = resid.where(valid & (n >= 5))
    resid = resid.replace([np.inf, -np.inf], np.nan)
    return resid.astype("float64")
