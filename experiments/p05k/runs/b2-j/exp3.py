import numpy as np
import pandas as pd


def _primary(d):
    close = d["hfq_close"].astype("float64")
    turn = d["turn"].astype("float64")
    trend = close / close.shift(5) - 1.0
    act = turn / turn.rolling(20, min_periods=15).mean()
    return trend * act


def _mask(d, prim):
    active = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    close = d["hfq_close"].astype("float64")
    ret5 = close / close.shift(5) - 1.0
    turn = d["turn"].astype("float64")
    m = active & np.isfinite(prim) & np.isfinite(ret5) & np.isfinite(turn)
    m = m & (m.sum(axis=1) >= 30).values[:, None]
    return m, ret5


def compute(d):
    prim = _primary(d)
    m, ret5 = _mask(d, prim)
    out = prim.where(m).astype("float64")
    return out
