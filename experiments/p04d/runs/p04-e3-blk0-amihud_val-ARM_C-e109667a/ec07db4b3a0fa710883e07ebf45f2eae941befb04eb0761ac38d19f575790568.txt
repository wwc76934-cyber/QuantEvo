import numpy as np
import pandas as pd

WINDOW = 15


def compute(data):
    """Trailing 15-session Amihud illiquidity.

    Daily illiquidity = |hfq_close/hfq_close.shift(1) - 1| / amount,
    with amount == 0 treated as NaN. Factor is the arithmetic mean over a
    full trailing 15-session window (min_periods=15 => any NaN in the
    window, including gaps from inactive observations, leaves NaN).
    """
    close = data["hfq_close"]
    amount = data["amount"]

    ret = close / close.shift(1) - 1.0
    daily_illiq = ret.abs() / amount.where(amount != 0)  # amount==0 -> NaN
    daily_illiq = daily_illiq.replace([np.inf, -np.inf], np.nan)

    factor = daily_illiq.rolling(window=WINDOW, min_periods=WINDOW).mean()
    return factor
