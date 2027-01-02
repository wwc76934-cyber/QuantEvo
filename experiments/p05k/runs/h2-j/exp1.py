import numpy as np
import pandas as pd


def _primary(d):
    high = d["hfq_high"].astype("float64")
    low = d["hfq_low"].astype("float64")
    close = d["hfq_close"].astype("float64")
    mid = (high + low) / 2.0
    half = (high - low) / 2.0
    clv = (close - mid) / half
    clv = clv.where(half > 0)
    f = clv.rolling(5, min_periods=5).mean()
    return f.astype("float64")


def _ret5(d):
    close = d["hfq_close"].astype("float64")
    return close.pct_change(5, fill_method=None).astype("float64")


def _common_mask(d, f, r5):
    act = (d["in_csi500"].astype("float64") == 1.0) & (d["tradable"].astype("float64") == 1.0)
    m = act & np.isfinite(f) & np.isfinite(r5)
    cnt = m.sum(axis=1)
    m = m & (cnt >= 30).to_frame().reindex(columns=m.columns).fillna(False).astype(bool)
    return m


def compute(d):
    f = _primary(d)
    r5 = _ret5(d)
    m = _common_mask(d, f, r5)
    out = f.where(m)
    return out.astype("float64")
