import numpy as np
import pandas as pd

W = 5
MIN_NAMES = 30

def _mask(d):
    op = d["hfq_open"].astype(float)
    cl = d["hfq_close"].astype(float)
    act = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    intra = cl / op - 1.0
    win = [intra.shift(k) for k in range(W)]
    ok = act.copy()
    for w in win:
        ok &= np.isfinite(w)
    ret5 = cl / cl.shift(5) - 1.0
    ok &= np.isfinite(ret5)
    return ok, win, ret5

def _primary(d):
    ok, win, ret5 = _mask(d)
    s = sum(win) / W
    s = s.where(ok)
    mu = s.mean(axis=1)
    sd = s.std(axis=1, ddof=0)
    z = s.sub(mu, axis=0).div(sd.replace(0.0, np.nan), axis=0)
    n = ok.sum(axis=1)
    z = z.where(n >= MIN_NAMES, other=np.nan)
    return z, ok, ret5

def compute(d):
    z, ok, ret5 = _primary(d)
    return z.astype("float64")
