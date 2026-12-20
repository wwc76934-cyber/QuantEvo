import numpy as np
import pandas as pd

def compute(d):
    close = d["hfq_close"].astype("float64").sort_index()
    in500 = d["in_csi500"].reindex_like(close)
    trad = d["tradable"].reindex_like(close)
    active = (in500 == 1) & (trad == 1)

    # 60-day trailing high/low of adjusted close, require >=50 valid obs and hi>lo
    win = 60
    minp = 50
    hi = close.rolling(win, min_periods=minp).max()
    lo = close.rolling(win, min_periods=minp).min()
    rng = hi - lo
    prp = (close - lo) / rng.where(rng > 0)

    # nuisance: 5-day close-to-close return
    ret5 = close.pct_change(5, fill_method=None)

    # identical joint finite mask for both variants
    mask = active & np.isfinite(prp) & np.isfinite(ret5)
    prp = prp.where(mask)
    ret5 = ret5.where(mask)

    # cross-sectional OLS residualization of prp on [1, ret5] per date
    y = prp.to_numpy(dtype="float64")
    x = ret5.to_numpy(dtype="float64")
    out = np.full_like(y, np.nan)
    for i in range(y.shape[0]):
        yi = y[i]
        xi = x[i]
        m = np.isfinite(yi) & np.isfinite(xi)
        n = int(m.sum())
        if n < 3:
            continue
        xv = xi[m]
        yv = yi[m]
        xm = xv.mean()
        ym = yv.mean()
        dx = xv - xm
        sxx = float(np.dot(dx, dx))
        if sxx <= 1e-18:
            continue
        beta = float(np.dot(dx, yv - ym)) / sxx
        alpha = ym - beta * xm
        out[i, m] = yv - (alpha + beta * xv)
    return pd.DataFrame(out, index=prp.index, columns=prp.columns, dtype="float64")
