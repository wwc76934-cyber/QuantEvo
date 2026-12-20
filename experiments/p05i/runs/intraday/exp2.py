import numpy as np
import pandas as pd

W = 5
MIN_NAMES = 30

def _primary(d):
    op = d["hfq_open"].astype(float)
    cl = d["hfq_close"].astype(float)
    act = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    intra = cl / op - 1.0
    # 5-session mean intraday return via rolling sum on shifted stack
    win = pd.concat([intra.shift(k) for k in range(W)], axis=0, keys=range(W))
    ok = act.copy()
    for k in range(W):
        ok &= np.isfinite(intra.shift(k))
    ret5 = cl / cl.shift(5) - 1.0
    ok &= np.isfinite(ret5)
    s = intra.rolling(W, min_periods=W).mean().where(ok)
    mu = s.mean(axis=1)
    sd = s.std(axis=1, ddof=0)
    z = s.sub(mu, axis=0).div(sd.replace(0.0, np.nan), axis=0)
    z = z.where(ok.sum(axis=1) >= MIN_NAMES, other=np.nan)
    return z, ok, ret5

def compute(d):
    z, ok, ret5 = _primary(d)
    # per-date OLS with intercept: z ~ 1 + ret5 on the common mask
    out = pd.DataFrame(np.nan, index=z.index, columns=z.columns, dtype="float64")
    for t in z.index:
        m = ok.loc[t].values & np.isfinite(z.loc[t].values) & np.isfinite(ret5.loc[t].values)
        if m.sum() < MIN_NAMES:
            continue
        y = z.loc[t].values[m]
        x = ret5.loc[t].values[m]
        X = np.column_stack([np.ones_like(x), x])
        beta, *_ = np.linalg.lstsq(X, y, rcond=None)
        res = y - X @ beta
        out.loc[t, z.columns[m]] = res
    return out.astype("float64")
