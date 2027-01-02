import numpy as np
import pandas as pd


def compute(data):
    """Volatility-scaled 5-day short-term reversal (higher => higher 5d fwd return).

    sig_t = -(close_t / close_{t-5} - 1) / std(daily returns, last 20 obs)

    Uses only information available at t's close. NaN where history is
    insufficient, the stock is not tradable, or it is not a CSI500 member.
    Returns a float DataFrame with the same axes as the input frames.

    This is the primary pre-registered signal (notes.md H1). A regime-gated
    variant (H2) was also tested and rejected; see report.md.
    """
    close = data["hfq_close"]

    r1 = close.pct_change(fill_method=None)
    r5 = close.pct_change(5, fill_method=None)
    vol = r1.rolling(20, min_periods=10).std()

    sig = -(r5 / vol.replace(0.0, np.nan))
    sig = sig.replace([np.inf, -np.inf], np.nan)

    tradable = data["tradable"]
    member = data["in_csi500"]
    sig = sig.where(tradable > 0).where(member > 0)

    return sig.astype(float)
