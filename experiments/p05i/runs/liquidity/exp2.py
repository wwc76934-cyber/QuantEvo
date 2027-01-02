import numpy as np
import pandas as pd

def compute(d):
    amount = d["amount"].astype(float)
    close = d["hfq_close"].astype(float)
    in500 = d["in_csi500"].fillna(0) == 1
    trad = d["tradable"].fillna(0) == 1

    amt_pos = amount.where(amount > 0)
    amt_short = amt_pos.rolling(5, min_periods=5).mean()
    amt_long = amt_pos.rolling(60, min_periods=55).mean()
    share = amt_short / amt_long
    F = np.log(share.where(share > 0))

    ret = close.pct_change(fill_method=None)
    vol10 = ret.rolling(10, min_periods=10).std(ddof=1)

    mask = in500 & trad & np.isfinite(F) & np.isfinite(vol10)
    F = F.where(mask)
    lo = F.quantile(0.01, axis=1)
    hi = F.quantile(0.99, axis=1)
    F = F.clip(lower=lo, upper=hi, axis=0)

    # challenge: per-date OLS residual of F on [1, vol10] on the same mask
    x = vol10.where(mask)
    y = F.where(mask)
    valid = mask & np.isfinite(x) & np.isfinite(y)
    xm = x.where(valid).mean(axis=1)
    ym = y.where(valid).mean(axis=1)
    xc = x.sub(xm, axis=0)
    yc = y.sub(ym, axis=0)
    sxx = (xc * xc).sum(axis=1, min_count=1)
    sxy = (xc * yc).sum(axis=1, min_count=1)
    beta = sxy / sxx.replace(0, np.nan)
    resid = yc - xc.mul(beta, axis=0)
    resid = resid.where(valid)
    return resid.astype("float64")
