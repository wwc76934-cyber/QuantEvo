import numpy as np
import pandas as pd


def compute(data):
    """Volatility-weighted short-term reversal (direction +1).

    Signal at day t uses only information up to and including day t:
      ret5  = close_t / close_{t-5} - 1                (past 5-day return)
      vol20 = std of daily returns over last 20 days
      volpct= cross-sectional percentile rank of vol20 (0..1, high-vol regime weight)
      S     = -ret5 * volpct
    Higher S (deeply negative past return in a high-vol name) should predict
    HIGHER open(t+1)->open(t+6) returns. NaN propagates; no imputation.
    """
    close = data["hfq_close"]

    ret5 = close / close.shift(5) - 1
    r1 = close.pct_change(fill_method=None)
    vol20 = r1.rolling(20, min_periods=10).std()
    volpct = vol20.rank(axis=1, pct=True)

    sig = -ret5 * volpct
    return sig.where(close.notna())
