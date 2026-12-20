import numpy as np
import pandas as pd

STRATEGY = {"top_k": 50, "frequency": "biweekly"}


def compute(d):
    high = d["hfq_high"].astype("float64")
    low = d["hfq_low"].astype("float64")
    close = d["hfq_close"].astype("float64")
    open_ = d["hfq_open"].astype("float64")
    rng = high - low
    upper = high - np.maximum(open_, close)
    ratio = upper / rng.where(rng > 0)
    ratio = ratio.clip(lower=0.0, upper=1.0)
    shadow5 = ratio.rolling(5, min_periods=5).mean()
    factor = -shadow5
    mask = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    factor = factor.where(mask)
    return factor.astype("float64")

_k_primary = compute
import numpy as np
import pandas as pd


def challenge(d, primary):
    # Diagnosis: the previous variant dropped cells where ret5 was NaN, so its valid
    # sample no longer matched the frozen primary's mask. Fix: keep the primary's exact
    # validity mask; where ret5 is missing, fall back to the cross-sectional mean of the
    # primary (zero residual) so the valid set is identical to primary.
    close = d["hfq_close"].astype("float64")
    ret5 = close / close.shift(5) - 1.0
    ret5 = ret5.where(np.isfinite(ret5))
    out = pd.DataFrame(np.nan, index=primary.index, columns=primary.columns, dtype="float64")
    for t in primary.index:
        y = primary.loc[t]
        valid = y.notna()
        if valid.sum() < 3:
            continue
        yv = y[valid].to_numpy(dtype="float64")
        xv = ret5.loc[t, valid].to_numpy(dtype="float64")
        xm = np.isfinite(xv)
        resid = np.zeros_like(yv)
        if xm.sum() >= 3:
            xc = xv[xm] - xv[xm].mean()
            denom = float(np.dot(xc, xc))
            if np.isfinite(denom) and denom > 0.0:
                yc = yv[xm] - yv[xm].mean()
                beta = float(np.dot(xc, yc) / denom)
                resid[xm] = yc - beta * xc
        out.loc[t, valid[valid].index] = resid
    return out.astype("float64")

def compute(d):
    return challenge(d, _k_primary(d))
