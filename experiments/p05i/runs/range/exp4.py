import numpy as np
import pandas as pd

def compute(d):
    close = d["hfq_close"].astype("float64").sort_index()
    active = (d["in_csi500"].reindex_like(close) == 1) & (d["tradable"].reindex_like(close) == 1)

    # trailing 60-day range (min 50 valid closes)
    hi = close.rolling(60, min_periods=50).max()
    lo = close.rolling(60, min_periods=50).min()
    rng = hi - lo
    prp = (close - lo) / rng.where(rng > 0)
    ret5 = close.pct_change(5, fill_method=None)

    mask = active & np.isfinite(prp) & np.isfinite(ret5)
    prp = prp.where(mask)
    ret5 = ret5.where(mask)

    # per-date cross-sectional OLS residual of prp on [1, ret5]
    res = pd.DataFrame(np.nan, index=prp.index, columns=prp.columns, dtype="float64")
    for dt in prp.index:
        y = prp.loc[dt]
        x = ret5.loc[dt]
        m = np.isfinite(y.to_numpy()) & np.isfinite(x.to_numpy())
        if m.sum() < 3:
            continue
        yv = y.to_numpy()[m]
        xv = x.to_numpy()[m]
        X = np.column_stack([np.ones_like(xv), xv])
        coef, *_ = np.linalg.lstsq(X, yv, rcond=None)
        r = yv - X @ coef
        row = np.full(len(y), np.nan)
        row[m] = r
        res.loc[dt] = row
    return res
