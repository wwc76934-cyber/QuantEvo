import numpy as np
import pandas as pd


def _primary(d):
    close = d["hfq_close"].astype("float64")
    lr = np.log(close).diff()
    neg2 = lr.clip(upper=0.0).pow(2)
    semi = np.sqrt(neg2.rolling(window=20, min_periods=15).mean())
    tot = lr.rolling(window=20, min_periods=15).std(ddof=1)
    fac = semi / tot.where(tot > 0.0)
    ret5 = close / close.shift(5) - 1.0
    active = (d["in_csi500"].astype("float64") == 1.0) & (d["tradable"].astype("float64") == 1.0)
    mask = active & np.isfinite(fac) & np.isfinite(ret5)
    mask &= (mask.sum(axis=1) >= 30).to_numpy()[:, None]
    return fac, ret5, mask


def compute(d):
    fac, ret5, mask = _primary(d)
    X = ret5.where(mask).to_numpy(dtype="float64")
    Y = fac.where(mask).to_numpy(dtype="float64")
    res = np.full(Y.shape, np.nan, dtype="float64")
    for i in range(Y.shape[0]):
        m = mask.iloc[i].to_numpy()
        if m.sum() < 30:
            continue
        x = X[i, m]
        y = Y[i, m]
        xc = x - x.mean()
        yc = y - y.mean()
        denom = float(np.dot(xc, xc))
        if denom <= 0.0:
            res[i, m] = yc
            continue
        b = float(np.dot(xc, yc)) / denom
        res[i, m] = yc - b * xc
    return pd.DataFrame(res, index=fac.index, columns=fac.columns).astype("float64")
