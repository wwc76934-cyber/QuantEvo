import numpy as np
import pandas as pd


def compute(data):
    """Daily instability of trading liquidity.

    LIQ_INSTAB(t) = 5-day rolling std of daily changes in log(amount)
    (volatility of liquidity growth), min_periods=3.

    Returns a float DataFrame dates x instruments, NaN for gaps.
    """
    amount = data["amount"]
    # log liquidity; non-positive or missing amount stays NaN (no imputation)
    log_amt = np.log(amount.where(amount > 0))
    dlog = log_amt.diff()
    instab = dlog.rolling(window=5, min_periods=3).std()
    return instab.astype(float)
