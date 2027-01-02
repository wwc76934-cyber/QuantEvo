import numpy as np
import pandas as pd

W = 20
MIN_NAMES = 30


def _primary(d):
    close = d["hfq_close"].astype("float64")
    ret = close.pct_change(fill_method=None)
    absr = ret.abs()
    # require full window of finite returns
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


def compute(d):
    prim = _primary(d)
    m, _ = _mask(d, prim)
    out = prim.where(m).astype("float64")
    return out
