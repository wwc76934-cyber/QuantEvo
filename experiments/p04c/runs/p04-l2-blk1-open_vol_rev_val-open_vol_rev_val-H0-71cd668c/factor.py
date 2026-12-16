import numpy as np
import pandas as pd


def _xs_rank01(df):
    """Cross-sectional rank to [0,1], NaN preserved, no imputation."""
    return df.rank(axis=1, pct=True)


def compute(data):
    """Volatility-conditioned short-term reversal.

    signal_t = xs_rank(-ret5_t) * xs_rank(vol20_t), both ranks centered at 0.
    High signal <=> recent loser AND high trailing volatility.
    Uses only info up to the t close (decision date); no imputation.
    """
    close = data["hfq_close"]

    # 5-day past return ending at t
    ret5 = close / close.shift(5) - 1.0

    # daily returns and 20d trailing volatility ending at t
    ret1 = close / close.shift(1) - 1.0
    vol20 = ret1.rolling(20, min_periods=20).std()

    leg_rev = _xs_rank01(-ret5) - 0.5
    leg_vol = _xs_rank01(vol20) - 0.5

    sig = leg_rev * leg_vol
    # keep NaN exactly where inputs are missing (product of NaN is NaN already,
    # but rank can fill nothing; ensure axes match)
    sig = sig.where(close.notna())
    assert sig.shape == close.shape
    return sig
