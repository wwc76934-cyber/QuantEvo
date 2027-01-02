import numpy as np
import pandas as pd

WINDOW = 15


def compute(data):
    """Trailing 15-session mean Amihud illiquidity:
    arithmetic mean over the last 15 sessions of
    |hfq_close/hfq_close.shift(1) - 1| / amount,
    with amount == 0 treated as NaN and a full 15-session window required.
    Returns a float DataFrame aligned with the input frames (dates x instruments).
    """
    close = data["hfq_close"]
    amount = data["amount"]

    # Daily absolute return from hfq close; first row is NaN via shift(1).
    ret = close / close.shift(1) - 1.0
    abs_ret = ret.abs()

    # Illiquidity ratio; amount == 0 (and NaN amount) -> NaN. No imputation.
    amt = amount.where(amount != 0)
    illiq = abs_ret / amt

    # Require a full 15-session window: min_periods = WINDOW.
    mean_illiq = illiq.rolling(window=WINDOW, min_periods=WINDOW).mean()

    return mean_illiq.astype(float)
