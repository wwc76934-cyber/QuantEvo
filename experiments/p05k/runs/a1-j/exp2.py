import numpy as np
import pandas as pd

def compute(d):
    high = d['hfq_high'].to_numpy(dtype='float64')
    low = d['hfq_low'].to_numpy(dtype='float64')
    close = d['hfq_close'].to_numpy(dtype='float64')
    open_ = d['hfq_open'].to_numpy(dtype='float64')
    in500 = d['in_csi500'].to_numpy(dtype='float64')
    trad = d['tradable'].to_numpy(dtype='float64')
    cols = d['hfq_close'].columns
    idx = d['hfq_close'].index

    rng = high - low
    with np.errstate(divide='ignore', invalid='ignore'):
        us = (high - np.maximum(open_, close)) / rng
    us = np.where(rng > 0, us, 0.0)
    us = np.where(np.isfinite(high) & np.isfinite(low) & np.isfinite(close) & np.isfinite(open_), us, np.nan)

    us_df = pd.DataFrame(us, index=idx, columns=cols)
    prim = -us_df.rolling(5, min_periods=5).mean()

    close_df = pd.DataFrame(close, index=idx, columns=cols)
    ret5 = close_df / close_df.shift(5) - 1.0

    active = (in500 == 1) & (trad == 1)
    mask = active & np.isfinite(prim.to_numpy()) & np.isfinite(ret5.to_numpy())
    cnt = mask.sum(axis=1)
    mask = mask & (cnt >= 30)[:, None]

    p = prim.to_numpy()
    r = ret5.to_numpy()
    res = np.full_like(p, np.nan, dtype='float64')
    for i in range(p.shape[0]):
        m = mask[i]
        if not m.any():
            continue
        x = r[i, m]
        y = p[i, m]
        xm = x.mean()
        ym = y.mean()
        dx = x - xm
        den = np.dot(dx, dx)
        if den > 0:
            b = np.dot(dx, y - ym) / den
        else:
            b = 0.0
        res[i, m] = (y - ym) - b * dx
    return pd.DataFrame(res, index=idx, columns=cols).astype('float64')
