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

_k_primary = compute
import numpy as np
import pandas as pd


def challenge(d, primary):
    close = d["hfq_close"].astype("float64")
    ret5 = close / close.shift(5) - 1.0

    # keep the exact primary availability mask; only residualize where ret5 exists
    p = primary.astype("float64")
    x = ret5.where(p.notna())

    pv = p.to_numpy(dtype="float64")
    xv = x.to_numpy(dtype="float64")
    out = np.full(pv.shape, np.nan, dtype="float64")

    for i in range(pv.shape[0]):
        y = pv[i]
        xx = xv[i]
        ok = np.isfinite(y) & np.isfinite(xx)
        if ok.sum() < 5:
            continue
        yy = y[ok]
        xo = xx[ok]
        xm = xo.mean()
        ym = yy.mean()
        dx = xo - xm
        den = float(np.dot(dx, dx))
        if den <= 0:
            continue
        b = float(np.dot(dx, yy - ym)) / den
        a = ym - b * xm
        out[i, ok] = yy - (a + b * xo)

    return pd.DataFrame(out, index=p.index, columns=p.columns, dtype="float64")

def compute(d):
    return challenge(d, _k_primary(d))
