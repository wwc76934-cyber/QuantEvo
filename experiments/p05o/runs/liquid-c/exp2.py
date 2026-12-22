import numpy as np
import pandas as pd

def signals(d):
    x0 = d['amount']
    x1 = d['volume']
    x2 = x0 / x1.where(x1 != 0)
    x3 = d['hfq_close']
    x4 = x2 / x3.where(x3 != 0)
    x5 = np.log(x4.where(x4>0))
    x6 = x5.rolling(20,min_periods=20).mean()
    x7 = x5 - x6
    x8 = x7.abs()
    return x4, x8

def transform(a,b,d):
    a = a.rank(axis=1,method="average",pct=True)
    b = b.rank(axis=1,method="average",pct=True)
    return a,b

import numpy as np
def compute(d):
    a,b=signals(d)
    active=(d['in_csi500']==1)&(d['tradable']==1)
    joint=(active) & np.isfinite(a) & np.isfinite(b)
    joint=joint.where(joint.sum(axis=1)>=40,False,axis=0)
    a,b=a.where(joint),b.where(joint)
    a,b=transform(a,b,d)
    joint=joint & np.isfinite(a) & np.isfinite(b)
    joint=joint.where(joint.sum(axis=1)>=40,False,axis=0)
    return b.where(joint).astype("float64")
