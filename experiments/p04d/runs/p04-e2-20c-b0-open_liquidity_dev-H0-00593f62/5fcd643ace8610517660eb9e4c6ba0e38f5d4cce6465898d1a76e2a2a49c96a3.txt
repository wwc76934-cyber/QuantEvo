import numpy as np
import pandas as pd

WINDOW = 10
MIN_OBS = 8


def compute(data):
    """Daily liquidity instability: rolling std of changes in log dollar turnover.

    Higher value = more unstable trading liquidity. Returns dates x instruments
    DataFrame with NaN for gaps (no imputation).
    """
    amount = data["amount"]
    log_amt = np.log(amount.replace(0.0, np.nan))
    dlog = log_amt.diff()                      # day-over-day change in log turnover
    instab = dlog.rolling(WINDOW, min_periods=MIN_OBS).std()
    return instab
