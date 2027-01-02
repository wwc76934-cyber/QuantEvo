import pandas as pd


def compute(data):
    """Traded-value ratio: amount / trailing 12-session arithmetic mean of amount.

    The mean includes today's observation and requires a FULL 12-session
    window of valid (non-NaN) observations; otherwise the result is NaN.
    No imputation, no file access. Returns float DataFrame (dates x instruments)
    with the same axes as the input frames.
    """
    amount = data["amount"]
    mean12 = amount.rolling(window=12, min_periods=12).mean()
    factor = amount / mean12
    return factor.astype(float)
