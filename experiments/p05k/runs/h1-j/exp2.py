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

    # 5-session rolling mean of body/range (t-4..t)
    prim = ratio.rolling(window=5, min_periods=5).mean()

    ret5 = c / c.shift(5) - 1.0

    mask = active & np.isfinite(prim) & np.isfinite(ret5)
    cnt = mask.sum(axis=1)
    mask = mask & (cnt >= 30).to_numpy()[:, None]

    P = prim.where(mask)
    R = ret5.where(mask)

    # Cross-sectional OLS of primary on [1, ret5] with intercept, per date
    X = pd.DataFrame({"one": np.ones_like(P.to_numpy()), "r": R.to_numpy()}, index=P.index)
    X = X.where(mask.to_numpy())
    y = P.to_numpy()
    x1 = X["one"].to_numpy()
    x2 = X["r"].to_numpy()
    m = mask.to_numpy()
    n = m.sum(axis=1)
    y0 = np.where(m, y, 0.0)
    a0 = np.where(m, x1, 0.0)
    a1 = np.where(m, x2, 0.0)
    s00 = a0.sum(axis=1)
    s01 = (a0 * a1).sum(axis=1)
    s11 = (a1 * a1).sum(axis=1)
    sy0 = (a0 * y0).sum(axis=1)
    sy1 = (a1 * y0).sum(axis=1)
    det = s00 * s11 - s01 * s01
    ok = (n >= 30) & (det > 1e-18)
    det_safe = np.where(ok, det, 1.0)
    b0 = (s11 * sy0 - s01 * sy1) / det_safe
    b1 = (s00 * sy1 - s01 * sy0) / det_safe
    fit = b0[:, None] * a0 + b1[:, None] * a1
    resid = np.where(m & ok[:, None], y - fit, np.nan)
    return pd.DataFrame(resid, index=P.index, columns=P.columns).astype("float64")
