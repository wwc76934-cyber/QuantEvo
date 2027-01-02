import numpy as np


def compute(data):
    """Volatility-expansion ratio: 5d / 20d trailing population std of log returns.

    Uses hfq_close only. Full windows required for both (min_periods = window).
    Output: float DataFrame, same axes as input, NaN for gaps/insufficient history.
    """
    close = data["hfq_close"]
    lr = np.log(close).diff()
    vol5 = lr.rolling(5, min_periods=5).std(ddof=0)
    vol20 = lr.rolling(20, min_periods=20).std(ddof=0)
    ratio = vol5 / vol20
    ratio = ratio.replace([np.inf, -np.inf], np.nan)
    return ratio.reindex(index=close.index, columns=close.columns)
