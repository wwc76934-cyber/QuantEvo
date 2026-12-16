import pandas as pd

WINDOW = 12


def compute(data):
    """Amount relative to its trailing 12-session arithmetic mean (incl. today).

    Requires a full 12-session window of valid observations; NaN otherwise.
    Returns float DataFrame with same axes as input frames.
    """
    amount = data["amount"]
    mean12 = amount.rolling(WINDOW, min_periods=WINDOW).mean()
    return amount / mean12
