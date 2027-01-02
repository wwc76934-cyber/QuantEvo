import numpy as np
import pandas as pd


def compute(data):
    """Volatility-scaled short-term reversal, direction +1 (higher => higher 5d return).

    S_t = -ret5_t * z(vol20_t)
      ret5_t  = close_t / close_{t-5} - 1            (hfq_close, up to and incl. day t)
      z(vol20_t) = cross-sectional z-score of the 20-day return volatility at day t

    Uses only information available at the close of day t. NaN preserved (no imputation).
    """
    close = data["hfq_close"]
    # past 5-day return, shift(1) not needed: ret5 at day t uses closes <= t,
    # forward window starts at open(t+1).
    ret5 = close / close.shift(5) - 1

    r1 = close / close.shift(1) - 1
    vol20 = r1.rolling(20, min_periods=10).std()

    # cross-sectional z-score of vol20 per day (no time-series info leakage)
    m = vol20.mean(axis=1)
    s = vol20.std(axis=1, ddof=0)
    zvol = vol20.sub(m, axis=0).div(s.replace(0, np.nan), axis=0)

    sig = -ret5 * zvol
    return sig.where(close.notna() & vol20.notna())
