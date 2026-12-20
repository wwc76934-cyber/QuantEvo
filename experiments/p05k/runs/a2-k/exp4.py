import numpy as np
import pandas as pd

STRATEGY = {"top_k": 50, "frequency": "biweekly"}


def compute(d):
    vol = d["volume"].astype("float64")
    in500 = d["in_csi500"].astype("float64")
    trad = d["tradable"].astype("float64")

    # daily log volume change; NaN preserved (no zero fill)
    lv = np.log(vol.where(vol > 0))
    dv = lv - lv.shift(1)

    # trailing 20-session mean/std of the log change (ddof=1, min_periods=20)
    mu = dv.rolling(20, min_periods=20).mean()
    sd = dv.rolling(20, min_periods=20).std(ddof=1)
    z = (dv - mu) / sd.where(sd > 0)

    # common active mask: current CSI500 member, tradable, finite signal
    mask = (in500 == 1) & (trad == 1) & np.isfinite(z)
    z = z.where(mask)

    # cross-sectional z-score within the masked cross-section
    cnt = z.notna().sum(axis=1)
    m = z.mean(axis=1)
    s = z.std(axis=1, ddof=1)
    f = z.sub(m, axis=0).div(s.where(s > 0), axis=0)

    # degenerate cross-sections (< 5 names) -> all NaN
    ok = (cnt >= 5).reindex(f.index).fillna(False)
    f = f.where(ok, axis=0)
    return f.astype("float64")
