import numpy as np
import pandas as pd


def compute(data):
    """Trailing 15-session mean Amihud illiquidity.

    illiq_t = |hfq_close_t / hfq_close_{t-1} - 1| / amount_t, amount==0 -> NaN.
    Factor = arithmetic mean of illiq over the trailing 15 sessions,
    requiring a full 15-session window (min_periods=15).
    """
    close = data['hfq_close']
    amount = data['amount']

    ret = close / close.shift(1) - 1.0
    amt = amount.replace(0, np.nan)  # amount==0 treated as NaN
    illiq = ret.abs() / amt

    factor = illiq.rolling(window=15, min_periods=15).mean()
    return factor
