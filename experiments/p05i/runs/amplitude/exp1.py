import numpy as np
import pandas as pd

ROLE = "main"

def compute(d):
    high = d["hfq_high"].astype("float64")
    low = d["hfq_low"].astype("float64")
    opn = d["hfq_open"].astype("float64")
    close = d["hfq_close"].astype("float64")
    in500 = d["in_csi500"]
    trad = d["tradable"]

    amp = (high - low) / opn.where(opn > 0)
    amp = amp.where((high >= low) & (opn > 0))
    base = amp.rolling(20, min_periods=15).mean()
    relamp = amp / base.where(base > 0)
    sig = -relamp

    ret5 = close / close.shift(5) - 1.0
    active = (in500 == 1) & (trad == 1)
    mask = active & np.isfinite(sig) & np.isfinite(ret5)
    cnt = mask.sum(axis=1)
    mask = mask & (cnt >= 30).to_numpy()[:, None]

    sig = sig.where(mask)
    if ROLE == "main":
        return sig.astype("float64")
    # challenge: per-date OLS residualization on ret5 with intercept, common mask
    y = sig.to_numpy(dtype="float64")
    x = ret5.to_numpy(dtype="float64")
    m = mask.to_numpy()
    out = np.full_like(y, np.nan)
    for i in range(y.shape[0]):
        mi = m[i]
        if mi.sum() < 30:
            continue
        xi = x[i, mi]; yi = y[i, mi]
        xc = xi - xi.mean(); yc = yi - yi.mean()
        den = np.dot(xc, xc)
        if den <= 0:
            continue
        b = np.dot(xc, yc) / den
        out[i, mi] = yc - b * xc
    return pd.DataFrame(out, index=sig.index, columns=sig.columns).astype("float64")
