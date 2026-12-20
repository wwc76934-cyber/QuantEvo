import numpy as np
import pandas as pd

def compute(d):
    close = d["hfq_close"].astype("float64").sort_index()
    active = (d["in_csi500"].reindex_like(close) == 1) & (d["tradable"].reindex_like(close) == 1)

    # trailing 60-day range via cumulative-free pandas rolling on reversed trick: use rolling max/min
    hi = close.rolling(60, min_periods=50).max()
    lo = close.rolling(60, min_periods=50).min()
    rng = hi - lo
    prp = (close - lo) / rng.where(rng > 0)
    ret5 = close.pct_change(5, fill_method=None)

    mask = active & np.isfinite(prp) & np.isfinite(ret5)
    prp = prp.where(mask)
    ret5 = ret5.where(mask)

    # vectorized cross-sectional OLS residualization on [1, ret5]
    y = prp.to_numpy(dtype="float64")
    x = ret5.to_numpy(dtype="float64")
    m = np.isfinite(y) & np.isfinite(x)
    cnt = m.sum(axis=1)
    y0 = np.where(m, y, 0.0)
    x0 = np.where(m, x, 0.0)
    ym = y0.sum(axis=1) / np.maximum(cnt, 1)
    xm = x0.sum(axis=1) / np.maximum(cnt, 1)
    dx = np.where(m, x - xm[:, None], 0.0)
    dy = np.where(m, y - ym[:, None], 0.0)
    sxx = (dx * dx).sum(axis=1)
    sxy = (dx * dy).sum(axis=1)
    ok = (cnt >= 3) & (sxx > 1e-18)
    beta = np.where(ok, sxy / np.where(ok, sxx, 1.0), 0.0)
    alpha = ym - beta * xm
    resid = y - (alpha[:, None] + beta[:, None] * x)
    resid = np.where(m & ok[:, None], resid, np.nan)
    return pd.DataFrame(resid, index=prp.index, columns=prp.columns, dtype="float64")
