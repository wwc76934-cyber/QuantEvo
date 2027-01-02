import numpy as np
import pandas as pd


def compute(d):
    vol = d["volume"].astype("float64")
    in500 = d["in_csi500"]
    trad = d["tradable"]

    # daily log volume change, causal
    lv = np.log(vol.where(vol > 0))
    dlogv = lv.diff()

    # five-day mean of daily log volume change (t-4..t)
    sig = dlogv.rolling(5, min_periods=5).mean()

    # require full 6-observation volume history t-5..t
    hist_ok = vol.notna().rolling(6, min_periods=6).sum().eq(6)

    mask = (in500 == 1) & (trad == 1) & hist_ok & sig.notna()

    # cross-sectional rank normalize within active universe
    s = sig.where(mask)
    r = s.rank(axis=1, pct=True) - 0.5
    out = r.where(mask)
    out = out.astype("float64")
    return out
