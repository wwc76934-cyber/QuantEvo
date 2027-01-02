import pandas as pd
import numpy as np


def compute(data):
    """
    Compute factor: amount divided by its trailing 12-session arithmetic mean including today.
    Require a full 12-session window (NaN when fewer than 12 valid observations).
    """
    amount = data['amount']
    # trailing 12-session mean, min_periods=12 ensures full window of valid observations
    rolling_mean = amount.rolling(window=12, min_periods=12).mean()
    factor = amount / rolling_mean
    # Ensure same axes and dtype float
    return factor.astype(float)