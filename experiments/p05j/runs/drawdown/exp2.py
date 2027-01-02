import numpy as np
import pandas as pd

def compute(d):
    close = d["hfq_close"].to_numpy(dtype="float64")
    active = ((d["in_csi500"] == 1) & (d["tradable"] == 1)).to_numpy()
    n, k = close.shape
    dd = np.full((n, k), np.nan)
    for i in range(59, n):
        w = close[i - 59:i + 1]
        mx = np.nanmax(np.where(np.isfinite(w), w, -np.inf), axis=0)
        mx[~np.isfinite(mx)] = np.nan
        with np.errstate(invalid="ignore", divide="ignore"):
            dd[i] = close[i] / mx - 1.0
    ret5 = np.full((n, k), np.nan)
    ret5[5:] = close[5:] / close[:-5] - 1.0
    mask = active & np.isfinite(dd) & np.isfinite(ret5)
    mask &= (mask.sum(axis=1) >= 30)[:, None]
    out = np.full((n, k), np.nan)
    for i in range(n):
        idx = np.flatnonzero(mask[i])
        if idx.size < 2:
            continue
        x = ret5[i, idx]
        y = dd[i, idx]
        xc = x - x.mean()
        yc = y - y.mean()
        den = np.dot(xc, xc)
        if den > 0:
            b = np.dot(xc, yc) / den
            out[i, idx] = yc - b * xc
        else:
            out[i, idx] = yc
    return pd.DataFrame(out, index=d["hfq_close"].index, columns=d["hfq_close"].columns).astype("float64")
