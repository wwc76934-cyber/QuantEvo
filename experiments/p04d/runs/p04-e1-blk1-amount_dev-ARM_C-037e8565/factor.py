import numpy as np
import pandas as pd

WINDOW = 12


def compute(data):
    """Dollar-volume ratio: amount_t / trailing 12-session arithmetic mean of
    amount (window includes today). Requires a full 12-session window of valid
    observations; NaN otherwise. No imputation, no file access."""
    amount = data["amount"].astype(float)

    # Positional rolling window over sessions (rows), including today.
    # min_periods=WINDOW => NaN unless all 12 observations in the window are valid.
    mean12 = amount.rolling(window=WINDOW, min_periods=WINDOW).mean()

    ratio = amount / mean12
    ratio = ratio.replace([np.inf, -np.inf], np.nan)
    return ratio.astype(float)
