import numpy as np
import pandas as pd

def signals(d):
    x0 = d['hfq_close'].astype("float64")
    x1 = x0 / x0.shift(1).where(x0.shift(1) != 0) - 1
    x2 = np.sign(x1)
    x3 = d['volume'].astype("float64")
    x4 = x2.rolling(20,min_periods=20).corr(x3).where((x2.rolling(20,min_periods=20).max() > x2.rolling(20,min_periods=20).min()) & (x3.rolling(20).max() > x3.rolling(20).min()))
    x5 = x4.abs()
    return x4, x5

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
