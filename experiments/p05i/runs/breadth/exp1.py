import numpy as np
import pandas as pd

W = 60

def _common_mask(d):
    close = d['hfq_close'].astype(float)
    turn = d['turn'].astype(float)
    active = (d['in_csi500'] == 1) & (d['tradable'] == 1)
    ret = close.pct_change(fill_method=None)
    logret = np.log(close / close.shift(1))
    ret5 = close / close.shift(5) - 1.0
    vol10 = logret.rolling(10, min_periods=10).std()
    low_turn60 = -turn.rolling(60, min_periods=60).mean()
    up = (ret > 0).astype(float).where(ret.notna())
    freq = up.rolling(W, min_periods=W).mean().shift(1)
    ctrl = [d['float_mv'], d['industry_id'], low_turn60, vol10, ret5]
    mask = active & freq.notna() & ret5.notna()
    for c in ctrl:
        mask = mask & c.notna()
    return freq, ret5, mask

def compute(d):
    freq, ret5, mask = _common_mask(d)
    return freq.where(mask).astype('float64')
