import numpy as np
import pandas as pd


def compute(data):
    """Liquidity instability: scale-free dispersion of daily dollar turnover.

    For each instrument, take log1p(amount) and compute its rolling standard
    deviation over a trailing 10-session window (min 8 valid sessions).
    Multiplying amount by any constant leaves this unchanged, so it measures
    instability of trading liquidity, not firm size or currency level.

    High value  = erratic day-to-day dollar volume (bursty/episodic trading).
    Low value  = steady, predictable liquidity.

    Returns float DataFrame, same axes as inputs, NaN where the panel is
    inactive or too few observations exist. No imputation.
    """
    amt = data["amount"].astype(float)
    la = np.log1p(amt)
    inst = la.rolling(window=10, min_periods=8).std()
    # require the stock to actually trade today (no imputation of gaps)
    inst = inst.where(amt.notna() & (amt > 0))
    return inst
