import pandas as pd


def compute(data):
    """Turnover-value ratio: amount / trailing 12-session arithmetic mean of amount (incl. today).

    Requires a full 12-session window of valid observations; NaN otherwise.
    """
    amount = data["amount"]

    # Count valid observations in trailing 12-session window (inclusive of today).
    valid = amount.notna().astype(float)
    win_valid = valid.rolling(window=12, min_periods=12).sum()

    mean12 = amount.rolling(window=12, min_periods=12).mean()

    ratio = amount / mean12
    # Require full 12 valid observations in the window.
    ratio = ratio.where(win_valid >= 12)

    if isinstance(ratio, pd.Series):
        ratio = ratio.to_frame()
    return ratio
