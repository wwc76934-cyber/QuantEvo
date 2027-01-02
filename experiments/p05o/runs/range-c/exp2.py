import numpy as np
import pandas as pd

def signals(d):
    x0 = d['hfq_close']
    x1 = d['hfq_low']
    x2 = x1.rolling(20,min_periods=20).min()
    x3 = x0 - x2
    x4 = d['hfq_high']
    x5 = x4.rolling(20,min_periods=20).max()
    x6 = x5 - x2
    x7 = x3 / x6.where(x6 != 0)
    x8 = x7 - 0.5
    x9 = x8.abs()
    return x7, x9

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
