import numpy as np
import pandas as pd


def compute(d):
    o = d["hfq_open"].astype("float64")
    c = d["hfq_close"].astype("float64")
    h = d["hfq_high"].astype("float64")
    l = d["hfq_low"].astype("float64")
    active = (d["in_csi500"] == 1) & (d["tradable"] == 1)

    rng = h - l
    body = (c - o).abs()
    ratio = body / rng.where(rng > 0)

    prim = ratio.rolling(window=5, min_periods=5).mean()
    ret5 = c / c.shift(5) - 1.0

    mask = active & np.isfinite(prim) & np.isfinite(ret5)
    cnt = mask.sum(axis=1)
    mask = mask & (cnt >= 30).to_numpy()[:, None]

    P = prim.where(mask)
    R = ret5.where(mask)

    y = P.to_numpy(dtype="float64")
    x = R.to_numpy(dtype="float64")
    m = mask.to_numpy(dtype=bool)
    n = m.sum(axis=1)

    y0 = np.where(m, y, 0.0)
    x0 = np.where(m, x, 0.0)
    sx = x0.sum(axis=1)
    sxx = (x0 * x0).sum(axis=1)
    sy = y0.sum(axis=1)
    sxy = (x0 * y0).sum(axis=1)
    det = n * sxx - sx * sx
    ok = (n >= 30) & (det > 1e-18)
    det_safe = np.where(ok, det, 1.0)
    b1 = (n * sxy - sx * sy) / det_safe
    b0 = (sy - b1 * sx) / np.maximum(n, 1)
    fit = b0[:, None] + b1[:, None] * x0
    resid = np.where(m & ok[:, None], y - fit, np.nan)
    return pd.DataFrame(resid, index=P.index, columns=P.columns).astype("float64")
