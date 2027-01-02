import numpy as np
import pandas as pd


def compute(d):
    op = d["hfq_open"].to_numpy(dtype="float64")
    cl = d["hfq_close"].to_numpy(dtype="float64")
    act = (d["in_csi500"].to_numpy(dtype="float64") == 1) & (
        d["tradable"].to_numpy(dtype="float64") == 1
    )

    # causal overnight gap: open_t / close_{t-1} - 1
    prev = np.full_like(cl, np.nan)
    prev[1:] = cl[:-1]
    gap = op / prev - 1.0

    # ret5 nuisance: 5-session close-to-close return, no fill
    r5 = np.full_like(cl, np.nan)
    r5[5:] = cl[5:] / cl[:-5] - 1.0

    mask = act & np.isfinite(gap) & np.isfinite(r5)
    mask &= mask.sum(axis=1, keepdims=True) >= 30

    # challenge: cross-sectional OLS residual of gap on ret5 with intercept
    res = np.full_like(gap, np.nan)
    for i in range(gap.shape[0]):
        m = mask[i]
        if not m.any():
            continue
        x = r5[i, m]
        y = gap[i, m]
        xm = x.mean()
        ym = y.mean()
        dx = x - xm
        den = np.dot(dx, dx)
        if den <= 0:
            continue
        b = np.dot(dx, y - ym) / den
        res[i, m] = y - ym - b * dx

    return pd.DataFrame(res, index=d["hfq_open"].index, columns=d["hfq_open"].columns).astype("float64")
