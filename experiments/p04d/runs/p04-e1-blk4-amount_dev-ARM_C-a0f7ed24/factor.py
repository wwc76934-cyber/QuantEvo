import numpy as np
import pandas as pd


def compute(data):
    """Amount / trailing 12-session arithmetic mean of amount (incl. today).

    Requires a full 12-session window: NaN when fewer than 12 valid
    (non-NaN) observations in the trailing window. No imputation.
    """
    amount = data["amount"]
    mean12 = amount.rolling(window=12, min_periods=12).mean()
    factor = amount / mean12
    factor = factor.replace([np.inf, -np.inf], np.nan)
    return factor.astype(float)
