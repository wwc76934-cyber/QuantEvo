import pandas as pd


def compute(data):
    """Turnover-value ratio: amount / trailing 12-session arithmetic mean of amount (incl. today).

    NaN unless all 12 sessions in the window have valid (non-NaN) amount.
    """
    amt = data["amount"]
    # Count valid observations in trailing 12-session window (incl. today), min_periods=12
    # => only rows with a full 12-session valid window get a value.
    roll_mean = amt.rolling(window=12, min_periods=12).mean()
    return amt / roll_mean
