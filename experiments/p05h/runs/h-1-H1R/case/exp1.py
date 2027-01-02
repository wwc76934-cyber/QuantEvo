import numpy as np
import pandas as pd

def _z(x):
    x = x.astype('float64')
    m = x.mean(axis=1)
    s = x.std(axis=1)
    return x.sub(m, axis=0).div(s.replace(0, np.nan), axis=0)

def _mask(d, x):
    ok = (d['in_csi500'] == 1) & (d['tradable'] == 1)
    return x.where(ok)

def compute(d):
    close = d['hfq_close'].astype('float64')
    turn = d['turn'].astype('float64')
    # low turnover: negative mean turnover over past 60d (causal, trailing)
    lt = -turn.rolling(60, min_periods=40).mean()
    # momentum: 230d return skipping last 20d
    mom = close.shift(20) / close.shift(230) - 1.0
    zl = _z(_mask(d, lt))
    zm = _z(_mask(d, mom))
    f = 0.5 * zl + 0.5 * zm + 0.25 * zl * zm
    return _mask(d, f)
