import numpy as np
import pandas as pd

def _asym(r, rng):
    up = np.sqrt((r.clip(lower=0.0) ** 2).rolling(20, min_periods=20).mean())
    dn = np.sqrt(((-r).clip(lower=0.0) ** 2).rolling(20, min_periods=20).mean())
    den = rng + 1e-12
    out = (up - dn) / den
    out = out.where(np.isfinite(out))
    return out.astype('float64')

def signals(d):
    c = d['hfq_close'].astype('float64')
    o = d['hfq_open'].astype('float64')
    h = d['hfq_high'].astype('float64')
    l = d['hfq_low'].astype('float64')
    rng = (h.rolling(20, min_periods=20).max() - l.rolling(20, min_periods=20).min()) / c
    r1 = c.pct_change(fill_method=None)
    a = _asym(r1, rng)
    r2 = c / o - 1.0
    b = _asym(r2, rng)
    return a, b

import numpy as np
def compute(d):
    a,b=signals(d)
    active=(d['in_csi500']==1)&(d['tradable']==1)
    joint=(active.rolling(21,min_periods=21).sum()==21) & np.isfinite(a) & np.isfinite(b)
    joint=joint.where(joint.sum(axis=1)>=40,False,axis=0)
    a,b=a.where(joint),b.where(joint)
    
    joint=joint & np.isfinite(a) & np.isfinite(b)
    joint=joint.where(joint.sum(axis=1)>=40,False,axis=0)
    return a.where(joint).astype("float64")
