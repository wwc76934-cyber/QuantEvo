import numpy as np
import pandas as pd

WINDOW = 20
MIN_OBS = 10


def compute(data):
    """Liquidity instability: std of daily changes in log dollar volume.

    LI_t = std( dlog_amount ) over past 20 days, requiring >= 10 valid
    changes in the window. Higher value = more erratic trading liquidity.
    Returns float DataFrame dates x instruments, NaN for gaps.
    """
    amount = data["amount"]
    tradable = data["tradable"]

    # daily change in log dollar volume; guard against non-positive amounts
    amt = amount.where(amount > 0)
    log_amt = np.log(amt)
    dlog = log_amt - log_amt.shift(1)

    # only use changes on days the stock actually traded (tradable flag)
    if tradable is not None:
        dlog = dlog.where(tradable.astype(float) > 0)

    roll_std = dlog.rolling(WINDOW, min_periods=MIN_OBS).std()

    # a stock-day is valid only if the stock is tradable today
    if tradable is not None:
        roll_std = roll_std.where(tradable.astype(float) > 0)

    return roll_std.astype(float)
