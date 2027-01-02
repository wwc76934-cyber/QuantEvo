import numpy as np
import pandas as pd


def compute(d):
    o = d["hfq_open"].astype("float64")
    c = d["hfq_close"].astype("float64")
    h = d["hfq_high"].astype("float64")
    l = d["hfq_low"].astype("float64")
    active = (d["in_csi500"] == 1) & (d["tradable"] == 1)

    rng = h - l
    body = (c - o).abs()
    ratio = body / rng.where(rng > 0)
    ratio = ratio.where(rng > 0)

    # 5-session rolling mean of body/range, signal at t uses ratios t-4..t
    prim = ratio.rolling(5, min_periods=5).mean()

    ret5 = c / c.shift(5) - 1.0

    mask = active & np.isfinite(prim) & np.isfinite(ret5)
    cnt = mask.sum(axis=1)
    mask = mask & (cnt >= 30).to_numpy()[:, None]

    out = prim.where(mask).astype("float64")
    return out
