import numpy as np
import pandas as pd


def signals(d):
    amount = d['amount'].astype('float64')
    a = amount.to_numpy(dtype='float64', copy=True)
    n, m = a.shape
    bad = ~np.isfinite(a) | (a < 0)

    def conc(win):
        # win: number of trailing sessions ending at t (inclusive)
        s1 = np.zeros((n, m))
        s2 = np.zeros((n, m))
        cnt = np.zeros((n, m))
        for k in range(win):
            x = np.full((n, m), np.nan)
            if k == 0:
                x[:] = a
            else:
                x[k:] = a[:-k]
            ok = np.isfinite(x) & (x >= 0)
            xv = np.where(ok, x, 0.0)
            s1 += xv
            s2 += xv * xv
            cnt += ok.astype('float64')
        eff = (s1 * s1) / (win * s2)
        out = -np.log(eff)
        out[(cnt < win) | (s1 <= 0) | (s2 <= 0)] = np.nan
        return out

    main = conc(21)
    # challenge: window t-25..t-5 -> shift main-like window by 5 rows
    lagged = conc(21)
    chal = np.full((n, m), np.nan)
    chal[5:] = lagged[:-5]
    # also require the 5 most recent rows to be finite non-negative so the
    # challenge is defined on the same continuous sample
    recent_ok = np.ones((n, m), dtype=bool)
    for k in range(5):
        x = np.full((n, m), np.nan)
        if k == 0:
            x[:] = a
        else:
            x[k:] = a[:-k]
        recent_ok &= np.isfinite(x) & (x >= 0)
    chal[~recent_ok] = np.nan
    main[bad] = np.nan
    return (pd.DataFrame(main, index=amount.index, columns=amount.columns, dtype='float64'),
            pd.DataFrame(chal, index=amount.index, columns=amount.columns, dtype='float64'))

import numpy as np
def compute(d):
    a,b=signals(d)
    active=(d['in_csi500']==1)&(d['tradable']==1)
    joint=(active.rolling(26,min_periods=26).sum()==26) & np.isfinite(a) & np.isfinite(b)
    joint=joint.where(joint.sum(axis=1)>=40,False,axis=0)
    a,b=a.where(joint),b.where(joint)
    
    joint=joint & np.isfinite(a) & np.isfinite(b)
    joint=joint.where(joint.sum(axis=1)>=40,False,axis=0)
    return a.where(joint).astype("float64")
