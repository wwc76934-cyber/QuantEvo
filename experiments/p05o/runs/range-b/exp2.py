import numpy as np
import pandas as pd


def signals(d):
    high = d['hfq_high'].astype('float64')
    low = d['hfq_low'].astype('float64')
    close = d['hfq_close'].astype('float64')

    hi60 = high.shift(1).rolling(60, min_periods=60).max()
    lo60 = low.shift(1).rolling(60, min_periods=60).min()
    rng = hi60 - lo60
    main = (close.shift(1) - lo60) / rng.where(rng > 0)
    main = main.astype('float64')

    h1 = high.shift(1)
    l1 = low.shift(1)
    c1 = close.shift(1)
    r1 = h1 - l1
    challenge = -(c1 - l1) / r1.where(r1 > 0)
    challenge = challenge.astype('float64')

    return main, challenge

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
