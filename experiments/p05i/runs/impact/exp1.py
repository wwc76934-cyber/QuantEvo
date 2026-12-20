import numpy as np
import pandas as pd


def _active(d):
    return (d["in_csi500"] == 1) & (d["tradable"] == 1)


def _common_mask(d, close, amount, ret5):
    act = _active(d)
    amt_ok = amount.rolling(5, min_periods=5).apply(lambda x: np.isfinite(x).all(), raw=True) > 0
    # vectorized finite check for amount window
    amt_fin = np.isfinite(amount)
    amt_ok = amt_fin.rolling(5, min_periods=5).sum() == 5
    c_ok = np.isfinite(close) & np.isfinite(close.shift(5))
    return act & c_ok & amt_ok & np.isfinite(ret5)


def _primary(d, mask):
    close = d["hfq_close"]
    amount = d["amount"]
    r5 = close.pct_change(5, fill_method=None)
    amt5 = amount.rolling(5, min_periods=5).mean()
    raw = r5 / amt5
    raw = raw.where(mask)
    mu = raw.mean(axis=1)
    sd = raw.std(axis=1, ddof=0)
    z = raw.sub(mu, axis=0).div(sd.replace(0.0, np.nan), axis=0)
    n = raw.notna().sum(axis=1)
    z = z.where(n >= 30, other=np.nan)
    return z.astype("float64")


def compute(d):
    close = d["hfq_close"]
    amount = d["amount"]
    ret5 = close.pct_change(5, fill_method=None)
    mask = _common_mask(d, close, amount, ret5)
    return _primary(d, mask)
