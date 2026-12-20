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

_k_primary = compute
import numpy as np
import pandas as pd


def challenge(d, primary):
    """One-variable cross-sectional OLS residualisation of the frozen main
    factor on ret5 (adjusted close / adjusted close shifted 5 sessions - 1),
    with intercept, same dates and same mask."""
    close = d["hfq_close"].astype("float64")
    ret5 = close / close.shift(5) - 1.0

    p = primary.astype("float64")
    x = ret5.reindex_like(p)

    # common mask: primary finite AND ret5 finite (same dates/mask as main)
    mask = np.isfinite(p) & np.isfinite(x)
    p = p.where(mask)
    x = x.where(mask)

    # cross-sectional OLS with intercept, per date, vectorised
    n = mask.sum(axis=1).astype("float64")
    xm = x.mean(axis=1)
    pm = p.mean(axis=1)
    xc = x.sub(xm, axis=0)
    pc = p.sub(pm, axis=0)
    sxx = (xc * xc).sum(axis=1)
    sxy = (xc * pc).sum(axis=1)
    b = sxy / sxx.where(sxx > 0)
    resid = pc - xc.mul(b, axis=0)

    # degenerate dates (too few names or no x dispersion) -> NaN
    ok = (n >= 5) & (sxx > 0)
    resid = resid.where(ok, axis=0)
    return resid.astype("float64")

def compute(d):
    return challenge(d, _k_primary(d))
