import numpy as np
import pandas as pd

def signals(d):
    x0 = d['turn']
    x1 = x0.rolling(5,min_periods=5).mean()
    x2 = x0.rolling(60,min_periods=60).mean()
    x3 = x1 / x2.where(x2 != 0)
    x4 = x3 - 1
    x5 = x4.abs()
    x6 = -x5
    return x3, x6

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
