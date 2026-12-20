import numpy as np
import pandas as pd

MIN_OBS = 30
MA_WIN = 60


def _common_mask(d):
    close = d["hfq_close"].astype("float64")
    active = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    ret5 = close.pct_change(5, fill_method=None)
    ma = close.rolling(MA_WIN, min_periods=MA_WIN).mean()
    dev = close / ma - 1.0
    mask = active & np.isfinite(close) & np.isfinite(ret5) & np.isfinite(dev)
    mask &= (mask.sum(axis=1) >= MIN_OBS).values[:, None]
    return dev, ret5, mask


def compute(d):
    dev, ret5, mask = _common_mask(d)
    x = dev.where(mask)
    mu = x.mean(axis=1)
    sd = x.std(axis=1, ddof=0)
    z = x.sub(mu, axis=0).div(sd.replace(0.0, np.nan), axis=0)
    z = z.where(mask)
    return z.astype("float64")
