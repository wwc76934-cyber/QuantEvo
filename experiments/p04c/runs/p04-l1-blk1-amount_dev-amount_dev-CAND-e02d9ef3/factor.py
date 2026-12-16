import pandas as pd


def compute(data):
    """Dollar-volume surprise: amount / trailing 12-session arithmetic mean of amount.

    Window includes today. Requires a full 12-session window: rolling with
    min_periods=12 yields NaN whenever fewer than 12 valid (non-NaN) amount
    observations fall inside the 12-row window. No imputation.

    Direction: +1 (high traded value today vs. recent norm predicts HIGHER
    future returns).
    """
    amount = data["amount"].astype(float)
    mean12 = amount.rolling(window=12, min_periods=12).mean()
    factor = amount / mean12
    return factor.astype(float)
