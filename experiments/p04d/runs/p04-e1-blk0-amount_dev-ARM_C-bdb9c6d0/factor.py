import pandas as pd
import numpy as np


def compute(data):
    """Liquidity factor: amount / trailing 12-session arithmetic mean of amount.

    Window includes today and spans the last 12 panel sessions. Requires a
    full window of 12 valid observations (NaN otherwise). No imputation.
    """
    amount = data["amount"]
    mean12 = amount.rolling(window=12, min_periods=12).mean()
    factor = amount / mean12
    return factor.astype(float)
