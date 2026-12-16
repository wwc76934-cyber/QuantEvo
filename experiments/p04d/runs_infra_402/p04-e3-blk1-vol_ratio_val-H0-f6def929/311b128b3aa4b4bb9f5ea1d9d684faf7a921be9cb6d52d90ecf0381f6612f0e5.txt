import numpy as np
import pandas as pd


def compute(data):
    """Short-term vs medium-term volatility ratio.

    factor(t) = std_5(log returns, ddof=0) / std_20(log returns, ddof=0)
    Trailing windows on hfq_close; full windows required for both
    (any NaN inside a window voids the observation).
    """
    close = data['hfq_close']
    log_ret = np.log(close).diff()

    vol5 = log_ret.rolling(5, min_periods=5).std(ddof=0)
    vol20 = log_ret.rolling(20, min_periods=20).std(ddof=0)

    # require full windows: count of non-NaN returns in each window must equal window length
    cnt5 = log_ret.rolling(5, min_periods=5).count()
    cnt20 = log_ret.rolling(20, min_periods=20).count()
    full = (cnt5 == 5) & (cnt20 == 20)

    factor = (vol5 / vol20).where(full)
    # enforce exact axes: dates x instruments
    factor = factor.reindex(index=close.index, columns=close.columns)
    return factor
