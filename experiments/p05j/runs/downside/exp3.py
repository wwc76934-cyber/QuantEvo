import numpy as np
import pandas as pd


def compute(d):
    close = d["hfq_close"].astype("float64")
    in500 = d["in_csi500"].astype("float64")
    trad = d["tradable"].astype("float64")

    logret = np.log(close / close.shift(1))
    neg = logret.where(logret < 0.0, 0.0)
    # downside semi-deviation over 20 sessions (min 15 valid)
    semi = np.sqrt(neg.pow(2).rolling(20, min_periods=15).mean())
    tot = logret.rolling(20, min_periods=15).std(ddof=1)
    factor = semi / tot
    factor = factor.where(tot > 0.0)

    ret5 = close / close.shift(5) - 1.0

    active = (in500 == 1.0) & (trad == 1.0)
    mask = active & np.isfinite(factor) & np.isfinite(ret5)
    cnt = mask.sum(axis=1)
    mask = mask & (cnt >= 30).to_numpy()[:, None]

    out = factor.where(mask).astype("float64")
    return out
