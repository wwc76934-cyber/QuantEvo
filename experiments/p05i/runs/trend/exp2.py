import numpy as np
import pandas as pd

MIN_OBS = 30
MA_WIN = 60


def _primary(d):
    close = d["hfq_close"].astype("float64")
    active = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    ret5 = close.pct_change(5, fill_method=None)
    ma = close.rolling(MA_WIN, min_periods=MA_WIN).mean()
    dev = close / ma - 1.0
    mask = active & np.isfinite(close) & np.isfinite(ret5) & np.isfinite(dev)
    mask &= (mask.sum(axis=1) >= MIN_OBS).values[:, None]
    x = dev.where(mask)
    mu = x.mean(axis=1)
    sd = x.std(axis=1, ddof=0)
    z = x.sub(mu, axis=0).div(sd.replace(0.0, np.nan), axis=0).where(mask)
    return z, ret5, mask


def compute(d):
    z, ret5, mask = _primary(d)
    # one-variable cross-sectional OLS residualization on ret5 with intercept
    y = z.where(mask)
    x = ret5.where(mask)
    xm = x.mean(axis=1)
    ym = y.mean(axis=1)
    xc = x.sub(xm, axis=0)
    yc = y.sub(ym, axis=0)
    sxx = (xc * xc).sum(axis=1)
    sxy = (xc * yc).sum(axis=1)
    beta = sxy / sxx.replace(0.0, np.nan)
    resid = yc - xc.mul(beta, axis=0)
    resid = resid.where(mask)
    return resid.astype("float64")
