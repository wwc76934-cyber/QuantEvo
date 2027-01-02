import pandas as pd


def compute(data):
    """Turnover-ratio factor: amount / trailing 12-session arithmetic mean of amount (incl. today).

    Requires a full 12-session window of valid observations; NaN otherwise.
    Returns a float DataFrame with the same axes as the input frames.
    """
    amount = data['amount']
    # Trailing 12-session arithmetic mean including today.
    # min_periods=12 => NaN unless all 12 sessions in the window have valid values.
    roll_mean = amount.rolling(window=12, min_periods=12).mean()
    factor = amount / roll_mean
    return factor.astype(float)
