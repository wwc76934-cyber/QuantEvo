import numpy as np
import pandas as pd


def compute(data):
    """Turnover-spike factor: amount / trailing 12-session mean of amount.

    Window includes today and requires all 12 sessions valid (min_periods=12),
    so early rows and rows with any NaN amount in the window are NaN.
    Direction: +1 (high traded value predicts higher future returns).
    """
    amount = data['amount'].astype(float)
    roll_mean = amount.rolling(window=12, min_periods=12).mean()
    fac = amount / roll_mean
    fac = fac.replace([np.inf, -np.inf], np.nan)
    return fac
