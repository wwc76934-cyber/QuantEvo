import numpy as np
import pandas as pd


def compute(data):
    """10-day price-volume concordance: rolling corr(daily return, dlog volume).

    Higher signal = price moves confirmed by volume ("量价齐升").
    Uses only data up to and including day t (no look-ahead).
    Returns float DataFrame dates x instruments, NaN where inputs are NaN.
    """
    close = data["hfq_close"]
    vol = data["volume"]

    ret = close / close.shift(1) - 1.0
    dlogv = np.log(vol.replace(0, np.nan)).diff()

    w = 10
    # Rolling correlation via running sums, computed per column (vectorized).
    def roll_corr(x, y, w):
        n = x.rolling(w).count() * 0 + w  # window length where enough data
        sx = x.rolling(w, min_periods=w).sum()
        sy = y.rolling(w, min_periods=w).sum()
        sxx = (x * x).rolling(w, min_periods=w).sum()
        syy = (y * y).rolling(w, min_periods=w).sum()
        sxy = (x * y).rolling(w, min_periods=w).sum()
        cov = sxy - sx * sy / w
        vx = sxx - sx * sx / w
        vy = syy - sy * sy / w
        return cov / np.sqrt(vx * vy.replace(0, np.nan))

    ic = roll_corr(ret, dlogv, w)
    return ic.astype(float)
