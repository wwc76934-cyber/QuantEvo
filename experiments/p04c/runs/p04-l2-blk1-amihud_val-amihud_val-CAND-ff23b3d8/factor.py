import numpy as np
import pandas as pd

WINDOW = 15


def compute(data):
    """Trailing 15-session mean Amihud illiquidity.

    illiq_t = |hfq_close_t / hfq_close_{t-1} - 1| / amount_t, amount==0 -> NaN.
    Arithmetic mean over a full 15-session window (all 15 values must be valid;
    any NaN in the window leaves the result NaN -- no imputation).
    Returns a float DataFrame with the same axes as the input frames.
    """
    close = data["hfq_close"]
    amount = data["amount"]

    ret = close / close.shift(1) - 1
    illiq = ret.abs() / amount.replace(0, np.nan)

    fac = illiq.rolling(WINDOW, min_periods=WINDOW).mean()
    return fac
