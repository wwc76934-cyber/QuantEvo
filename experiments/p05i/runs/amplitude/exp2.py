import numpy as np
import pandas as pd

ROLE = "challenge"

def compute(d):
    high = d["hfq_high"].to_numpy(dtype="float64")
    low = d["hfq_low"].to_numpy(dtype="float64")
    opn = d["hfq_open"].to_numpy(dtype="float64")
    close = d["hfq_close"].to_numpy(dtype="float64")
    in500 = d["in_csi500"].to_numpy()
    trad = d["tradable"].to_numpy()

    # daily relative amplitude
    with np.errstate(divide="ignore", invalid="ignore"):
        amp = np.where((opn > 0) & (high >= low), (high - low) / opn, np.nan)
    # 20-day rolling mean with min 15 valid obs (causal, vectorized)
    df_amp = pd.DataFrame(amp)
    base = df_amp.rolling(20, min_periods=15).mean().to_numpy()
    with np.errstate(divide="ignore", invalid="ignore"):
        sig = np.where(base > 0, -(amp / base), np.nan)

    ret5 = np.full_like(close, np.nan)
    ret5[5:] = close[5:] / close[:-5] - 1.0

    active = (in500 == 1) & (trad == 1)
    mask = active & np.isfinite(sig) & np.isfinite(ret5)
    cnt = mask.sum(axis=1)
    mask &= (cnt >= 30)[:, None]

    if ROLE == "main":
        return pd.DataFrame(np.where(mask, sig, np.nan), index=d["hfq_close"].index,
                            columns=d["hfq_close"].columns, dtype="float64")

    # challenge: cross-sectional OLS residual of sig on ret5 with intercept, common mask
    out = np.full_like(sig, np.nan)
    for i in np.flatnonzero(mask.any(axis=1)):
        mi = mask[i]
        xi = ret5[i, mi]; yi = sig[i, mi]
        xm = xi.mean(); ym = yi.mean()
        xc = xi - xm; yc = yi - ym
        den = float(xc @ xc)
        if den <= 0:
            continue
        b = float(xc @ yc) / den
        out[i, mi] = yc - b * xc
    return pd.DataFrame(out, index=d["hfq_close"].index, columns=d["hfq_close"].columns,
                        dtype="float64")
