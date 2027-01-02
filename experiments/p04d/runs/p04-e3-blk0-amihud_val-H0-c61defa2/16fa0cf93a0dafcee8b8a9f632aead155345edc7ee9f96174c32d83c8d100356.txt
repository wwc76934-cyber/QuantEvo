import numpy as np
import pandas as pd

WINDOW = 15


def compute(data):
    """Trailing 15-session mean Amihud illiquidity:
    mean of |hfq_close/hfq_close.shift(1) - 1| / amount,
    amount==0 treated as NaN, full 15-session window required.
    """
    close = data['hfq_close']
    amount = data['amount']

    ret = close / close.shift(1) - 1.0
    illiq = ret.abs() / amount
    illiq = illiq.where(amount != 0)  # amount==0 -> NaN

    # min_periods=WINDOW => requires all 15 sessions non-NaN in the window
    fac = illiq.rolling(WINDOW, min_periods=WINDOW).mean()
    return fac
