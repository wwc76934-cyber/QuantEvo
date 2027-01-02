import numpy as np
import pandas as pd


def signals(d):
    amount = d['amount'].astype('float64')
    volume = d['volume'].astype('float64')
    close = d['hfq_close'].astype('float64')
    valid = (volume > 0) & (amount > 0) & (close > 0)
    x = (amount / volume - close) / close
    x = x.where(valid)
    main = x.rolling(20, min_periods=20).mean()
    chal = x.copy()
    return main.astype('float64'), chal.astype('float64')

import numpy as np
def compute(d):
    a,b=signals(d)
    active=(d['in_csi500']==1)&(d['tradable']==1)
    joint=(active) & np.isfinite(a) & np.isfinite(b)
    joint=joint.where(joint.sum(axis=1)>=40,False,axis=0)
    a,b=a.where(joint),b.where(joint)
    
    joint=joint & np.isfinite(a) & np.isfinite(b)
    joint=joint.where(joint.sum(axis=1)>=40,False,axis=0)
    return a.where(joint).astype("float64")
