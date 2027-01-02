import pandas as pd


def compute(data):
    """Turnover-spike factor: amount / trailing 12-session mean amount.

    Window includes today and spans 12 sessions. The rolling mean uses
    min_periods=12, so the ratio is NaN unless all 12 observations in the
    window are valid (no imputation). Axes match the input wide frames.
    """
    amount = data["amount"]
    mean12 = amount.rolling(window=12, min_periods=12).mean()
    ratio = amount / mean12
    return ratio.astype(float)
