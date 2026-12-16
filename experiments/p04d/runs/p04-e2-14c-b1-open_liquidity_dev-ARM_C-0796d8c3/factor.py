import numpy as np
import pandas as pd


def compute(data):
    """VARIANT (incremental-value test): LJI adjusted for basic controls.
    Core signal: RMS of day-over-day changes in log(amount) over past 5 days.
    Adjustment: subtract cross-sectional ranks of past-5d return (reversal)
    and past-5d volatility from the LJI rank (rank-difference residual).
    """
    amount = data["amount"]
    close = data["hfq_close"]
    log_a = np.log(amount.where(amount > 0))
    d = log_a - log_a.shift(1)

    def rms(win):
        v = win.to_numpy(dtype=float)
        v = v[np.isfinite(v)]
        if v.size < 4:
            return np.nan
        return float(np.sqrt(np.mean(v * v)))

    lji = d.rolling(5, min_periods=4).apply(rms, raw=False)

    ret1 = close / close.shift(1) - 1.0
    rev5 = close / close.shift(5) - 1.0
    vol5 = ret1.rolling(5, min_periods=4).std()

    n = lji.notna() & rev5.notna() & vol5.notna()
    rl = lji.where(n).rank(axis=1)
    r0 = rev5.where(n).rank(axis=1)
    r1 = vol5.where(n).rank(axis=1)
    out = rl - r0 - r1
    out = out.replace([np.inf, -np.inf], np.nan)
    return out.where(n).astype(float)
