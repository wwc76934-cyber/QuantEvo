import numpy as np
import pandas as pd

WINDOW = 20      # rolling window in trading days (inclusive of t)
MIN_OBS = 10     # minimum observations in window, else NaN


def compute(data):
    """Liquidity instability: rolling coefficient of variation of daily dollar
    volume (amount) over the past WINDOW days, using only information up to day t.

    Returns a float DataFrame, dates x instruments, NaN where history is
    insufficient or the stock is not tradable / not in the index at t.
    """
    amount = data["amount"]
    tradable = data["tradable"]
    in_csi500 = data["in_csi500"]

    mean = amount.rolling(WINDOW, min_periods=MIN_OBS).mean()
    std = amount.rolling(WINDOW, min_periods=MIN_OBS).std()
    cv = std / mean

    mask = (
        tradable.notna()
        & (tradable.fillna(0) > 0)
        & in_csi500.notna()
        & (in_csi500.fillna(0) > 0)
    )
    out = cv.where(mask)
    return out.astype(float)
