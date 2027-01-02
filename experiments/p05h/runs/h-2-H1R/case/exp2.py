import numpy as np
import pandas as pd


def _cs_z(s):
    mu = s.mean(axis=1)
    sd = s.std(axis=1, ddof=0)
    return s.sub(mu, axis=0).div(sd.replace(0, np.nan), axis=0)


def compute(d):
    """Challenge: volume-shock reversal residualized on short-term return reversal.

    Tests whether the abnormal-volume channel adds information beyond plain
    5-day reversal. shock_vol = log(amount) - 60d mean log(amount);
    ret5 = close/close.shift(5) - 1. Per date, cross-sectionally regress
    z(shock_vol) on z(ret5) over the active universe and keep the residual,
    negated (reversal direction).
    """
    amount = d["amount"].astype("float64")
    close = d["hfq_close"].astype("float64")
    in_u = (d["in_csi500"] == 1) & (d["tradable"] == 1)

    la = np.log(amount.where(amount > 0))
    shock = la - la.rolling(60, min_periods=40).mean()
    ret5 = close / close.shift(5) - 1.0

    zv = _cs_z(shock.where(in_u))
    zr = _cs_z(ret5.where(in_u))

    # per-date OLS residual of zv on zr (vectorized)
    ok = zv.notna() & zr.notna()
    zv_ = zv.where(ok)
    zr_ = zr.where(ok)
    n = ok.sum(axis=1).astype("float64")
    mx = zr_.mean(axis=1)
    my = zv_.mean(axis=1)
    cov = ((zr_.sub(mx, axis=0)) * (zv_.sub(my, axis=0))).sum(axis=1)
    var = ((zr_.sub(mx, axis=0)) ** 2).sum(axis=1)
    beta = cov / var.replace(0, np.nan)
    resid = zv_ - beta.values[:, None] * zr_

    f = -resid
    f = f.where(in_u)
    return f.astype("float64")
