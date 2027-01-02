import numpy as np
import pandas as pd

W = 20
MIN_NAMES = 30


def _primary(d):
    close = d["hfq_close"].astype("float64")
    ret = close.pct_change(fill_method=None)
    absr = ret.abs()
    cnt = absr.rolling(W, min_periods=W).count()
    mx = absr.rolling(W, min_periods=W).max()
    tot = absr.rolling(W, min_periods=W).sum()
    share = mx / tot.where(tot > 0)
    share = share.where(cnt == W)
    return -share


def _mask(d, prim):
    active = (d["in_csi500"].astype("float64") == 1) & (d["tradable"].astype("float64") == 1)
    close = d["hfq_close"].astype("float64")
    ret5 = close / close.shift(5) - 1.0
    m = active & np.isfinite(prim) & np.isfinite(ret5)
    m = m & (m.sum(axis=1) >= MIN_NAMES).to_numpy()[:, None]
    return m, ret5


def _resid_on_ret5(prim, ret5, m):
    y = prim.where(m).to_numpy(dtype="float64")
    x = ret5.where(m).to_numpy(dtype="float64")
    out = np.full(y.shape, np.nan)
    for i in range(y.shape[0]):
        row = m.to_numpy()[i]
        if row.sum() < MIN_NAMES:
            continue
        yi = y[i, row]
        xi = x[i, row]
        X = np.column_stack([np.ones(xi.size), xi])
        beta, *_ = np.linalg.lstsq(X, yi, rcond=None)
        out[i, row] = yi - X @ beta
    return pd.DataFrame(out, index=prim.index, columns=prim.columns)


def compute(d):
    prim = _primary(d)
    m, ret5 = _mask(d, prim)
    res = _resid_on_ret5(prim, ret5, m)
    return res.astype("float64")
