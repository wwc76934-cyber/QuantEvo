import numpy as np
import pandas as pd


def _vol20(d):
    c = d['hfq_close']
    lr = np.log(c / c.shift(1))
    # need 20 log returns -> 21 closes
    vol = lr.rolling(20, min_periods=20).std(ddof=0)
    return -vol


def compute(d):
    sig = _vol20(d)
    active = (d['in_csi500'] == 1) & (d['tradable'] == 1)
    c = d['hfq_close']
    finite = np.isfinite(c)
    # all 21 closes finite
    ok = finite.rolling(21, min_periods=21).sum() == 21
    mask = active & ok & np.isfinite(sig)
    out = sig.where(mask)
    cnt = mask.sum(axis=1)
    out = out.where(cnt >= 40, axis=0)
    return out.astype('float64')

_k_primary = compute
import numpy as np
import pandas as pd


def challenge(d, primary):
    c = d['hfq_close']
    h = d['hfq_high']
    l = d['hfq_low']
    rng = (h - l) / c
    r20 = rng.rolling(20, min_periods=20).mean()
    sig = -r20
    active = (d['in_csi500'] == 1) & (d['tradable'] == 1)
    fin = np.isfinite(c) & np.isfinite(h) & np.isfinite(l)
    ok = fin.rolling(21, min_periods=21).sum() == 21
    _ = d['turn']
    mask = active & ok & np.isfinite(sig) & np.isfinite(primary)
    out = sig.where(mask)
    cnt = mask.sum(axis=1)
    out = out.where(cnt >= 40, axis=0)
    return out.astype('float64')

def compute(d):
    return challenge(d, _k_primary(d))
