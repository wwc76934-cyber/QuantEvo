import numpy as np


def compute(data):
    """Volatility-expansion ratio: 5d trailing log-return population std (ddof=0)
    divided by 20d trailing log-return population std (ddof=0).

    Full windows required for both (min_periods = window). NaN for gaps.
    No file access; operates only on the supplied wide frames.
    """
    close = data["hfq_close"]
    lr = np.log(close).diff()
    std5 = lr.rolling(5, min_periods=5).std(ddof=0)
    std20 = lr.rolling(20, min_periods=20).std(ddof=0)
    ratio = std5 / std20
    # guard against degenerate zero medium-term vol (0/0 -> NaN, x/0 -> inf)
    return ratio.replace([np.inf, -np.inf], np.nan)
