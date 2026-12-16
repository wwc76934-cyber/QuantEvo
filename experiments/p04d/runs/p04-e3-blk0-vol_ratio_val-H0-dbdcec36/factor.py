import numpy as np
import pandas as pd


def compute(data):
    """Volatility-ratio factor: 5d trailing population std of daily log
    returns divided by 20d trailing population std (ddof=0), full windows
    required for both. NaN wherever windows are incomplete or inputs are NaN.
    """
    close = data["hfq_close"]
    logret = np.log(close).diff()

    short = logret.rolling(5, min_periods=5).std(ddof=0)
    long_ = logret.rolling(20, min_periods=20).std(ddof=0)

    with np.errstate(divide="ignore", invalid="ignore"):
        ratio = short / long_
    ratio = ratio.replace([np.inf, -np.inf], np.nan)

    # guard: degenerate zero long-run std -> undefined ratio
    ratio = ratio.mask(long_ == 0)

    if not ratio.index.equals(close.index):
        ratio = ratio.reindex(index=close.index, columns=close.columns)
    return ratio
