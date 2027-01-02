import numpy as np
import pandas as pd


def _gap(d):
    o = d['hfq_open']
    c = d['hfq_close']
    prev = c.shift(1)
    with np.errstate(divide='ignore', invalid='ignore'):
        g = o / prev - 1.0
    return g.where(np.isfinite(g))


def compute(d):
    g = _gap(d)
    active = (d['in_csi500'] == 1) & (d['tradable'] == 1)
    mask = g.notna() & active
    cnt = mask.sum(axis=1)
    ok = mask & (cnt >= 40).to_numpy()[:, None]
    out = g.where(ok)
    return out.astype('float64')
