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


def _resid_row(y, x):
    yv = y.to_numpy(dtype="float64")
    xv = x.to_numpy(dtype="float64")
    ok = np.isfinite(yv) & np.isfinite(xv)
    out = np.full(yv.shape, np.nan)
    if ok.sum() < 5:
        return out
    yy = yv[ok]
    xx = xv[ok]
    xm = xx.mean()
    ym = yy.mean()
    dx = xx - xm
    den = float(np.dot(dx, dx))
    if den <= 0:
        return out
    b = float(np.dot(dx, yy - ym)) / den
    a = ym - b * xm
    out[ok] = yy - (a + b * xx)
    return out


def challenge(d, primary):
    close = d["hfq_close"].astype("float64")
    in500 = d["in_csi500"]
    trad = d["tradable"]
    vol = d["volume"].astype("float64")

    # past five-day close return ret5 = close_t / close_{t-5} - 1
    ret5 = close / close.shift(5) - 1.0

    # same common mask as main: active, tradable, 6-obs volume history, primary present
    hist_ok = vol.notna().rolling(6, min_periods=6).sum().eq(6)
    mask = (in500 == 1) & (trad == 1) & hist_ok & primary.notna() & ret5.notna()

    p = primary.where(mask)
    x = ret5.where(mask)

    out = pd.DataFrame(np.nan, index=p.index, columns=p.columns, dtype="float64")
    for i in range(len(p.index)):
        out.iloc[i] = _resid_row(p.iloc[i], x.iloc[i])
    return out.astype("float64")

def compute(d):
    return challenge(d, _k_primary(d))
