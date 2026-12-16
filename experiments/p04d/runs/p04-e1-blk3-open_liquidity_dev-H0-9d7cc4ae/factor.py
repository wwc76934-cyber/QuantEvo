import numpy as np
import pandas as pd


def compute(data):
    """Liquidity instability: mean |Δ log(amount)| over trailing 5 days.

    High values = day-to-day swings in traded amount (bursty/unstable liquidity).
    Returns a float DataFrame, dates x instruments, NaN where data is missing.
    """
    amt = data["amount"]
    loga = np.log(amt.where(amt > 0))
    dlog = loga - loga.shift(1)
    instab = dlog.abs().rolling(5, min_periods=3).mean()

    tr = data.get("tradable")
    if tr is not None:
        instab = instab.where(tr == 1)
    return instab.astype(float)
