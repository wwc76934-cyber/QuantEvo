import numpy as np
import pandas as pd


def signals(d):
    c = d['hfq_close'].astype('float64')
    ret = c.pct_change(fill_method=None)
    absr = ret.abs()
    path = absr.rolling(20, min_periods=20).sum()
    net = c / c.shift(20) - 1.0
    main = net / (path + 1e-8)
    challenge = net
    return main.astype('float64'), challenge.astype('float64')

import numpy as np
def compute(d):
    a,b=signals(d)
    active=(d['in_csi500']==1)&(d['tradable']==1)
    joint=(active) & np.isfinite(a) & np.isfinite(b)
    joint=joint.where(joint.sum(axis=1)>=40,False,axis=0)
    a,b=a.where(joint),b.where(joint)
    
    joint=joint & np.isfinite(a) & np.isfinite(b)
    joint=joint.where(joint.sum(axis=1)>=40,False,axis=0)
    return b.where(joint).astype("float64")
