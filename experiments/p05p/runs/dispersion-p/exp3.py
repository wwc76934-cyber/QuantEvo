import numpy as np
import pandas as pd

def _ordered_sum(frame, window):
    data = frame.to_numpy(dtype="float64")
    out = np.full(data.shape, np.nan)
    n = len(data) - window + 1
    if n > 0:
        out[window-1:] = data[:n]
        for i in range(1, window):
            out[window-1:] += data[i:i+n]
    return pd.DataFrame(out, index=frame.index, columns=frame.columns)

def signals(d):
    x0 = d['hfq_close'].astype("float64")
    x1 = d['hfq_open'].astype("float64")
    x2 = x0 / x1.where(x1 != 0)
    x3 = x2 - 1
    x4 = x3.rolling(5,min_periods=5).std(ddof=1)
    x5 = -x4
    x6 = _ordered_sum(x4, 60) / 60
    x7 = x4 - x6
    x8 = x7.abs()
    x9 = -x8
    return x5, x9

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
