import numpy as np
import pandas as pd

def signals(d):
    x0 = d['hfq_close'].astype("float64")
    x1 = x0 - x0.shift(1)
    x2 = np.sign(x1)
    x3 = d['volume'].astype("float64")
    x4 = x3 - x3.shift(1)
    x5 = x4 / x3.where(x3 != 0)
    x6 = x2.rolling(20,min_periods=20).corr(x5).where((x2.rolling(20,min_periods=20).max() > x2.rolling(20,min_periods=20).min()) & (x5.rolling(20).max() > x5.rolling(20).min()))
    x7 = x6.abs()
    return x6, x7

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
