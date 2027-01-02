import numpy as np
import pandas as pd


def compute(data):
    """Liquidity instability (headline factor, v1): 20d coefficient of variation
    of daily dollar turnover (amount).

    Higher value = more erratic day-to-day trading liquidity.
    Hypothesis: higher instability predicts LOWER 5-day forward returns.
    Output: dates x instruments, NaN for gaps. No imputation. No file access.
    """
    amount = data["amount"]
    tradable = data["tradable"]

    # require strictly positive turnover to form a meaningful CV
    amt = amount.where(amount > 0)

    mean20 = amt.rolling(20, min_periods=15).mean()
    std20 = amt.rolling(20, min_periods=15).std()

    cv = std20 / mean20

    # only tradeable names, no imputation of inactive observations
    cv = cv.where(tradable > 0)
    return cv
