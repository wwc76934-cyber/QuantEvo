import numpy as np
import pandas as pd


def compute(d):
    high = d["hfq_high"].astype("float64")
    low = d["hfq_low"].astype("float64")
    close = d["hfq_close"].astype("float64")
    op = d["hfq_open"].astype("float64")

    # daily upper-shadow ratio: (high - max(open, close)) / (high - low)
    rng = high - low
    top = np.maximum(op, close)
    shadow = (high - top) / rng.where(rng > 0)
    shadow = shadow.clip(0.0, 1.0)

    # 20-day trailing mean (causal, as-of t)
    us20 = shadow.rolling(20, min_periods=20).mean()

    # past five-day close-to-close return (nuisance for the challenge)
    ret5 = close.pct_change(5, fill_method=None)

    mask = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    us20 = us20.where(mask)
    ret5 = ret5.where(mask)

    # cross-sectional OLS residualization of us20 on ret5 with intercept
    y = us20.to_numpy(dtype="float64")
    x = ret5.to_numpy(dtype="float64")
    resid = np.full_like(y, np.nan)
    for i in range(y.shape[0]):
        yi = y[i]
        xi = x[i]
        ok = np.isfinite(yi) & np.isfinite(xi)
        n = int(ok.sum())
        if n < 3:
            continue
        xv = xi[ok]
        yv = yi[ok]
        xm = xv.mean()
        ym = yv.mean()
        dx = xv - xm
        denom = float(np.dot(dx, dx))
        if denom <= 0.0:
            continue
        beta = float(np.dot(dx, yv - ym)) / denom
        alpha = ym - beta * xm
        resid[i, ok] = yv - (alpha + beta * xv)

    out = pd.DataFrame(resid, index=us20.index, columns=us20.columns)
    out = out.replace([np.inf, -np.inf], np.nan)
    return out.astype("float64")
