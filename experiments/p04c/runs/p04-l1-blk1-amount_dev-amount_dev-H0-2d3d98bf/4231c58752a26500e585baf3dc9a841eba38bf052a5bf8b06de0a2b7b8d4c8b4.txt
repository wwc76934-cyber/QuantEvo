import pandas as pd


def compute(data):
    """Turnover shock: amount / trailing 12-session mean of amount (incl. today).

    Requires a full 12-session window of valid observations (NaN otherwise).
    """
    amount = data["amount"]
    mean12 = amount.rolling(window=12, min_periods=12).mean()
    return amount / mean12
