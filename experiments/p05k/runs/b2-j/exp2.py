import numpy as np
import pandas as pd


def compute(d):
    close = d["hfq_close"].to_numpy(dtype="float64")
    turn = d["turn"].to_numpy(dtype="float64")
    in500 = d["in_csi500"].to_numpy() == 1
    trad = d["tradable"].to_numpy() == 1

    n, k = close.shape
    trend = np.full((n, k), np.nan)
    trend[5:] = close[5:] / close[:-5] - 1.0
    ret5 = trend.copy()

    # causal trailing 20-day mean of turnover, min 15 obs
    tdf = pd.DataFrame(turn)
    mean_turn = tdf.rolling(20, min_periods=15).mean().to_numpy()
    act = turn / mean_turn
    prim = trend * act

    active = in500 & trad
    mask = active & np.isfinite(prim) & np.isfinite(ret5) & np.isfinite(turn)
    mask &= (mask.sum(axis=1) >= 30)[:, None]

    # challenge: per-date OLS residual of prim on [1, ret5] on common mask
    res = np.full((n, k), np.nan)
    for i in range(n):
        m = mask[i]
        if m.sum() < 30:
            continue
        x = ret5[i, m]
        y = prim[i, m]
        xm = x.mean()
        ym = y.mean()
        dx = x - xm
        den = np.dot(dx, dx)
        if not np.isfinite(den) or den <= 0:
            res[i, m] = y - ym
            continue
        b = np.dot(dx, y - ym) / den
        res[i, m] = y - ym - b * dx
    return pd.DataFrame(res, index=d["hfq_close"].index, columns=d["hfq_close"].columns).astype("float64")
