import numpy as np
import pandas as pd


def compute(data):
    """Vol-weighted short-term reversal: -ret5 * vol20 percentile (direction +1).

    Higher signal = past loser with high recent volatility -> predicted higher 5-day return.
    Leak-free: uses only close prices up to and including day t.
    """
    close = data["hfq_close"]

    # past 5-day return, info up to t
    ret5 = close / close.shift(5) - 1

    # daily returns and 20d volatility up to t
    ret1 = close / close.shift(1) - 1
    vol20 = ret1.rolling(20, min_periods=20).std()

    # cross-sectional percentile rank of vol20 among names with valid ret5
    volr = vol20.rank(axis=1, pct=True)
    volr = volr.where(ret5.notna())

    sig = -ret5 * volr

    # keep NaN where the raw ingredients are missing (no imputation)
    sig = sig.where(ret5.notna() & vol20.notna())
    return sig
