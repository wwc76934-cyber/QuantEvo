import numpy as np
import pandas as pd


def compute(data):
    """LIQ-INST v1: instability of trading liquidity (primary factor).

    Coefficient of variation of daily `amount` over the trailing 5 sessions.
    Higher value = more unstable liquidity. No imputation: any NaN inside the
    window (inactive day) makes the whole window NaN; a full 5-day window with
    a positive mean is required. Returns a float DataFrame dates x instruments
    with the same axes as the input frames and NaN for gaps.

    (Supplementary run #2 tested the cross-sectional residual of this factor
    orthogonalized to 10d volatility and 5d reversal; see report.md.)
    """
    amount = data["amount"]

    roll_mean = amount.rolling(5, min_periods=5).mean()
    roll_std = amount.rolling(5, min_periods=5).std(ddof=1)

    cv = roll_std / roll_mean.where(roll_mean > 0)
    cv = cv.replace([np.inf, -np.inf], np.nan)

    # Align axes exactly with the input frames (dates x instruments).
    cv = cv.reindex(index=amount.index, columns=amount.columns)
    return cv.astype(float)
