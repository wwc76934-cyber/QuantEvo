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
    x0 = d['hfq_open'].astype("float64")
    x1 = d['hfq_close'].astype("float64")
    x2 = x0 / x1.where(x1 != 0)
    x3 = x2 - 1
    x4 = _ordered_sum(x3, 5) / 5
    x5 = x4.abs()
    x6 = -x5
    return x4, x6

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
