import pandas as pd


WINDOW = 12


def compute(data):
    """Amount relative to its trailing 12-session arithmetic mean (incl. today).

    ratio_t = amount_t / mean(amount_{t-11..t})
    NaN unless all 12 sessions in the window are valid observations.
    """
    amount = data['amount']
    mean_amt = amount.rolling(WINDOW, min_periods=WINDOW).mean()
    ratio = amount / mean_amt
    return ratio.where(mean_amt.notna())
