import numpy as np
import pandas as pd


def compute(data):
    """Liquidity-instability factor: 5-day std of daily log-changes in
    Amihud illiquidity (|close-to-close return| / amount).

    Returns a float DataFrame, dates x instruments, same axes as inputs,
    NaN where inputs are missing (no imputation).
    """
    close = data["hfq_close"]
    amount = data["amount"]

    ret = close.pct_change(fill_method=None)
    amihud = ret.abs() / amount
    # log-change of scaled Amihud: scale chosen so log(1+x) is well-behaved
    log_am = np.log1p(1e9 * amihud)
    dlog = log_am - log_am.shift(1)

    instab = dlog.rolling(5, min_periods=4).std()

    # guard: require today's Amihud itself to be observable
    instab = instab.where(amihud.notna() & amount.notna() & ret.notna())
    return instab.astype(float)
