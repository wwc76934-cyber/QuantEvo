import numpy as np
import pandas as pd


def compute(data):
    """Trailing 15-session Amihud illiquidity.

    Daily illiquidity = |hfq_close / hfq_close.shift(1) - 1| / amount,
    with amount == 0 treated as NaN. Factor is the arithmetic mean over a
    trailing 15-session window, requiring a full window (min_periods=15),
    so any NaN inside the window propagates to NaN (no imputation).
    """
    close = data["hfq_close"]
    amount = data["amount"]

    ret = close / close.shift(1) - 1.0
    daily_illiq = ret.abs() / amount.replace(0, np.nan)

    factor = daily_illiq.rolling(window=15, min_periods=15).mean()
    return factor
