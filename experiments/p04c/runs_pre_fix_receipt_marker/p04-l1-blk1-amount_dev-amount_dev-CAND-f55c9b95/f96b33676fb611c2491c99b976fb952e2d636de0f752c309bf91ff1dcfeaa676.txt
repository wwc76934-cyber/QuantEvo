import pandas as pd


def compute(data):
    """Relative traded-value spike: amount / trailing 12-session arithmetic
    mean of amount (window includes today). Requires a full 12-session
    window of valid observations; NaN otherwise. No imputation."""
    amount = data["amount"].astype(float)
    mean12 = amount.rolling(window=12, min_periods=12).mean()
    factor = amount / mean12
    return factor.astype(float)
