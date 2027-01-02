import numpy as np
import pandas as pd

WINDOW = 15


def compute(data):
    """Trailing 15-session mean Amihud illiquidity.

    illiq_t = |hfq_close_t / hfq_close_{t-1} - 1| / amount_t, amount==0 -> NaN.
    Factor = arithmetic mean of illiq over the trailing 15 sessions,
    requiring a full 15-session window (min_periods=WINDOW).
    Returns a float DataFrame, dates x instruments, same axes, NaN for gaps.
    """
    close = data['hfq_close']
    amount = data['amount']

    ret = close / close.shift(1) - 1
    abs_ret = ret.abs()

    amt = amount.mask(amount == 0)
    illiq = abs_ret / amt

    fac = illiq.rolling(window=WINDOW, min_periods=WINDOW).mean()

    fac = fac.reindex(index=close.index, columns=close.columns)
    return fac.astype(float)
