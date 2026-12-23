import numpy as np
import pandas as pd

def signals(d):
    x0 = d['hfq_open'].astype("float64")
    x1 = x0 / x0.shift(1).where(x0.shift(1) != 0) - 1
    x2 = d['hfq_close'].astype("float64")
    x3 = x2 / x2.shift(1).where(x2.shift(1) != 0) - 1
    x4 = x1 - x3
    x5 = x4.abs()
    x6 = x5.rolling(20,min_periods=20).mean()
    x7 = x6.rolling(40,min_periods=40).mean()
    x8 = x6 - x7
    x9 = x8.abs()
    x10 = -x9
    return x6, x10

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
