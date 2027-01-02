import numpy as np
import pandas as pd


def compute(d):
    close = d["hfq_close"]
    amount = d["amount"]

    # common finite mask (identical for main and challenge)
    act = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    ret5 = close.pct_change(5, fill_method=None)
    amt_fin = np.isfinite(amount.to_numpy(dtype="float64"))
    amt_ok = pd.DataFrame(amt_fin, index=amount.index, columns=amount.columns).rolling(
        5, min_periods=5).sum() == 5
    c_ok = np.isfinite(close) & np.isfinite(close.shift(5))
    mask = act & c_ok & amt_ok & np.isfinite(ret5)

    # primary factor: 5-day return per unit of 5-day mean amount, z-scored
    r5 = close.pct_change(5, fill_method=None)
    amt5 = amount.rolling(5, min_periods=5).mean()
    raw = (r5 / amt5).where(mask)
    mu = raw.mean(axis=1)
    sd = raw.std(axis=1, ddof=0)
    z = raw.sub(mu, axis=0).div(sd.replace(0.0, np.nan), axis=0)
    z = z.where(raw.notna().sum(axis=1) >= 30, other=np.nan)

    # challenge: per-date OLS of primary on [1, ret5] on the same mask, return residuals
    Z = z.to_numpy(dtype="float64")
    X = ret5.to_numpy(dtype="float64")
    out = np.full_like(Z, np.nan)
    for i in range(Z.shape[0]):
        zi = Z[i]
        xi = X[i]
        ok = np.isfinite(zi) & np.isfinite(xi)
        if ok.sum() < 30:
            continue
        x = xi[ok]
        y = zi[ok]
        A = np.column_stack([np.ones_like(x), x])
        coef, *_ = np.linalg.lstsq(A, y, rcond=None)
        out[i, ok] = y - A @ coef
    return pd.DataFrame(out, index=z.index, columns=z.columns, dtype="float64")
