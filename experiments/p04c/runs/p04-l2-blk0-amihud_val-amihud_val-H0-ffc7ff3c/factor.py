import numpy as np


WINDOW = 15


def compute(data):
    """Trailing 15-session mean Amihud illiquidity:
    mean of |hfq_close/hfq_close.shift(1) - 1| / amount over the last 15
    sessions, requiring a full 15-session window (all values non-NaN).
    amount == 0 is treated as NaN. No imputation.
    """
    close = data['hfq_close']
    amount = data['amount']

    ret = close / close.shift(1) - 1.0
    illiq = ret.abs() / amount.replace(0, np.nan)

    # min_periods=WINDOW on a WINDOW-sized rolling window => full window required
    fac = illiq.rolling(WINDOW, min_periods=WINDOW).mean()
    return fac
