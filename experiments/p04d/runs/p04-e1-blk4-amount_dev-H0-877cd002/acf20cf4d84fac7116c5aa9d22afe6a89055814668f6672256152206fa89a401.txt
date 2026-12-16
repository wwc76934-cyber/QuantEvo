import pandas as pd


def compute(data):
    """Turnover-spike factor: amount / trailing 12-session mean of amount (incl. today).

    Requires a full 12-observation window; NaN otherwise. No imputation.
    """
    amount = data["amount"]

    # Count valid observations in trailing 12-session window (inclusive of today).
    valid = amount.notna().astype(float)
    cnt = valid.rolling(window=12, min_periods=1).sum()

    mean12 = amount.rolling(window=12, min_periods=12).mean()

    fac = amount / mean12
    fac = fac.where(cnt >= 12)
    return fac
