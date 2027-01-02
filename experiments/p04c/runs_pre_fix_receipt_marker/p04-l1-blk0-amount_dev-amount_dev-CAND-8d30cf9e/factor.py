import pandas as pd

WINDOW = 12


def compute(data):
    """Amount relative to its trailing 12-session arithmetic mean (incl. today).

    factor_t = amount_t / mean(amount_{t-11..t})
    Requires a full 12-session window of valid (non-NaN) observations;
    NaN otherwise. No imputation.
    """
    amount = data['amount']
    mean12 = amount.rolling(window=WINDOW, min_periods=WINDOW).mean()
    factor = amount / mean12
    return factor
