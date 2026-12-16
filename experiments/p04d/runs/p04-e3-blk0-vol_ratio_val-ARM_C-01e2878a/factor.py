import numpy as np


def compute(data):
    """Volatility-expansion factor: 5d trailing log-return population std
    divided by 20d trailing log-return population std (ddof=0, full windows).

    Hypothesis (assigned direction -1): high short/medium vol ratio predicts
    LOWER 5-day forward returns.
    """
    close = data["hfq_close"]
    lr = np.log(close).diff()
    std5 = lr.rolling(5, min_periods=5).std(ddof=0)
    std20 = lr.rolling(20, min_periods=20).std(ddof=0)
    fac = std5 / std20
    return fac.astype(float)
