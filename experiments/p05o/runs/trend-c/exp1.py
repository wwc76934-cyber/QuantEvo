import numpy as np
import pandas as pd

def signals(d):
    x0 = d['hfq_close']
    x1 = x0 / x0.shift(1).where(x0.shift(1) != 0) - 1
    x2 = x1.abs()
    x3 = x2.rolling(20,min_periods=20).mean()
    x4 = x1.rolling(20,min_periods=20).std(ddof=1)
    x5 = x3 / x4.where(x4 != 0)
    x6 = x1.rolling(20,min_periods=20).mean()
    x7 = x6 / x4.where(x4 != 0)
    x8 = x7.abs()
    x9 = -x8
    return x5, x9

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
    return a.where(joint).astype("float64")
