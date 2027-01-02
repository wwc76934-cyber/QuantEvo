import numpy as np, pandas as pd

def compute(d):
    v = d['volume'].astype('float64')
    lv = np.log(v.where(v > 0))
    ch = lv - lv.shift(1)
    s = -ch.rolling(60, min_periods=60).std(ddof=1)
    act = (d['in_csi500'] == 1) & (d['tradable'] == 1)
    s = s.where(act)
    cnt = s.notna().sum(axis=1)
    s = s.where(cnt >= 40, axis=0)
    return s.astype('float64')

_k_primary = compute
import numpy as np, pandas as pd

def challenge(d, primary):
    v = d['volume'].astype('float64')
    lv = np.log(v.where(v > 0))
    s = -lv.rolling(60, min_periods=60).std(ddof=1)
    act = (d['in_csi500'] == 1) & (d['tradable'] == 1)
    s = s.where(act)
    m = primary.notna() & s.notna()
    s = s.where(m)
    cnt = s.notna().sum(axis=1)
    s = s.where(cnt >= 40, axis=0)
    return s.astype('float64')

def compute(d):
    return challenge(d, _k_primary(d))
