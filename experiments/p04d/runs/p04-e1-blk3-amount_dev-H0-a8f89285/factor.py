import pandas as pd


def compute(data):
    """Turnover-ratio factor: amount / trailing 12-session arithmetic mean of amount.

    Window includes today (sessions t-11 .. t). Requires a full 12-session
    window of valid (non-NaN) observations; NaN otherwise. No imputation.
    """
    amount = data['amount'].astype(float)
    mean12 = amount.rolling(window=12, min_periods=12).mean()
    factor = amount / mean12
    return factor.astype(float)
