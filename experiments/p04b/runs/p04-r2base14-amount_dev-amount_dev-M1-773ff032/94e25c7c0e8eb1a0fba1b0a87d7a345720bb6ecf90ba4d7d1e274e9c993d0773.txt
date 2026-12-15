import pandas as pd


WINDOW = 12


def compute(data):
    """Amount / trailing 12-session arithmetic mean of amount (incl. today).

    Requires a full 12-session window of valid observations; NaN otherwise.
    Returns a float DataFrame with the same axes as the input frames.
    """
    amount = data["amount"]
    # min_periods=WINDOW enforces 12 valid observations in the trailing window
    mean12 = amount.rolling(WINDOW, min_periods=WINDOW).mean()
    ratio = amount / mean12
    return ratio.astype(float)
