import numpy as np
import pandas as pd

def _z(df):
    m = df.mean(axis=1)
    s = df.std(axis=1)
    return df.sub(m, axis=0).div(s.replace(0, np.nan), axis=0)

def _base(d):
    amt = d["amount"].astype(float)
    ratio = amt / amt.shift(1)
    stab = -ratio.rolling(20, min_periods=15).std()
    ret5 = d["hfq_close"].astype(float) / d["hfq_close"].astype(float).shift(5) - 1.0
    rev = -ret5
    mask = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    stab = stab.where(mask)
    rev = rev.where(mask)
    return _z(stab), _z(rev)

def compute(d):
    za, zb = _base(d)
    return za + zb
