import pandas as pd

WINDOW = 12


def compute(data):
    """Dollar-volume ratio: amount(t) / trailing 12-session mean of amount (incl. today).

    Requires a full 12-session window of valid (non-NaN) observations; NaN otherwise.
    Returns float DataFrame, dates x instruments, same axes as inputs.
    """
    amount = data["amount"]
    roll_mean = amount.rolling(window=WINDOW, min_periods=WINDOW).mean()
    factor = amount / roll_mean
    return factor
