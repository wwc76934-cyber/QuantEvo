import numpy as np
import pandas as pd


def _signed_eff(close, w):
    ret = close.pct_change(fill_method=None)
    var = ret.abs().rolling(w, min_periods=w).sum()
    net = close / close.shift(w) - 1.0
    eff = (net.abs() / var).where(var > 0)
    sgn = np.sign(net).where(net != 0)
    return (sgn * eff).astype('float64')


def signals(d):
    close = d['hfq_close'].astype('float64')
    main = _signed_eff(close, 20)
    # challenge: signed efficiency of the most recent 10-day leg (different ordering)
    challenge = _signed_eff(close, 10)
    return main, challenge

import numpy as np
def compute(d):
    a,b=signals(d)
    active=(d['in_csi500']==1)&(d['tradable']==1)
    joint=(active) & np.isfinite(a) & np.isfinite(b)
    joint=joint.where(joint.sum(axis=1)>=30,False,axis=0)
    a,b=a.where(joint),b.where(joint)
    
    joint=joint & np.isfinite(a) & np.isfinite(b)
    joint=joint.where(joint.sum(axis=1)>=30,False,axis=0)
    return b.where(joint).astype("float64")
