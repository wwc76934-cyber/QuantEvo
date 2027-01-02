import numpy as np
import pandas as pd

def compute(d):
    high = d['hfq_high'].astype('float64')
    low = d['hfq_low'].astype('float64')
    close = d['hfq_close'].astype('float64')
    open_ = d['hfq_open'].astype('float64')
    in500 = d['in_csi500'].astype('float64')
    trad = d['tradable'].astype('float64')

    rng = high - low
    top = np.maximum(open_, close)
    us = (high - top) / rng.where(rng > 0)
    us = us.where(rng > 0, 0.0)
    us = us.where(high.notna() & low.notna() & close.notna() & open_.notna())

    prim = -us.rolling(5, min_periods=5).mean()

    ret5 = close / close.shift(5) - 1.0

    active = (in500 == 1) & (trad == 1)
    mask = active & np.isfinite(prim) & np.isfinite(ret5)
    cnt = mask.sum(axis=1)
    mask = mask & (cnt >= 30).values[:, None]

    out = prim.where(mask).astype('float64')
    return out
