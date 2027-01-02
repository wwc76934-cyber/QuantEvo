import pandas as pd


def compute(data):
    """Amount relative to its trailing 12-session arithmetic mean (incl. today).

    factor_t = amount_t / mean(amount_{t-11..t})
    Requires a full 12-session window: NaN when fewer than 12 valid
    (non-NaN) observations fall in the trailing 12-session window.
    No imputation; axes preserved from the input wide frame.
    """
    amount = data["amount"]
    mean12 = amount.rolling(window=12, min_periods=12).mean()
    factor = amount / mean12
    return factor
