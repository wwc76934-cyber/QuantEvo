import numpy as np
import pandas as pd


def compute(data):
    """Volatility-weighted short-term reversal, leak-free.

    F(t) = -ret5(t) * (1 + zvol(t))
      ret5(t): close(t)/close(t-5) - 1  (uses closes up to t only)
      zvol(t): cross-sectional z-score of 20d std of daily close returns, clipped [-3,3]

    Higher F predicts higher 5-day forward open-to-open returns (direction +1).
    NaN propagates; no imputation, no file access.
    """
    close = data["hfq_close"]

    ret5 = close / close.shift(5) - 1
    r1 = close.pct_change()
    vol20 = r1.rolling(20, min_periods=10).std()

    vmean = vol20.mean(axis=1)
    vstd = vol20.std(axis=1).replace(0.0, np.nan)
    zvol = vol20.sub(vmean, axis=0).div(vstd, axis=0).clip(-3, 3)

    fac = -ret5 * (1.0 + zvol)
    return fac.replace([np.inf, -np.inf], np.nan)
