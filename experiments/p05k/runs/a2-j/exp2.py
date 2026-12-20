import numpy as np
import pandas as pd

def compute(d):
    vol = d['volume'].astype('float64')
    close = d['hfq_close'].astype('float64')
    ret5 = close / close.shift(5) - 1.0
    active = (d['in_csi500'] == 1) & (d['tradable'] == 1)

    # five daily relative volume changes, causal, vectorized via shifted columns
    ratios = []
    for k in range(5):
        r = vol.shift(k) / vol.shift(k + 1) - 1.0
        ratios.append(r.where(np.isfinite(r)))
    sig = sum(ratios) / 5.0

    mask = active & np.isfinite(sig) & np.isfinite(ret5)
    mask = mask & (mask.sum(axis=1) >= 30).to_numpy()[:, None]

    # challenge: cross-sectional OLS of sig on [1, ret5] on common mask
    Y = sig.where(mask).to_numpy(dtype='float64')
    X = ret5.where(mask).to_numpy(dtype='float64')
    res = np.full_like(Y, np.nan)
    for i in range(Y.shape[0]):
        y = Y[i]
        x = X[i]
        ok = np.isfinite(y) & np.isfinite(x)
        if ok.sum() < 30:
            continue
        yy = y[ok]
        xx = x[ok]
        xm = xx.mean()
        ym = yy.mean()
        dx = xx - xm
        denom = np.dot(dx, dx)
        beta = np.dot(dx, yy - ym) / denom if denom > 0 else 0.0
        res[i, ok] = yy - (ym + beta * dx)
    return pd.DataFrame(res, index=sig.index, columns=sig.columns).astype('float64')
