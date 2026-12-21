import numpy as np
import pandas as pd


def compute(d):
    """Temporal concentration of recent trading value in the dynamic CSI500.

    Signal = -HHI20, where HHI20 is the Herfindahl index of the last 20
    sessions' trading amount (scale-free).  Higher concentration -> more
    negative score -> predicted positive Rank IC against the 5-day
    forward open-to-open return.
    """
    amount = d["amount"]
    in_csi500 = d["in_csi500"]
    tradable = d["tradable"]

    # Same-day active mask: current index member and tradable, no future info.
    active = (in_csi500 == 1) & (tradable == 1)
    active = active & amount.notna()

    # Mask BEFORE transforms: non-active names become NaN so they never
    # enter the rolling window or the cross-sectional statistic.
    amt = amount.where(active)

    # 20-session sum and sum of squares, strictly causal (window ends at t).
    win = 20
    s1 = amt.rolling(win, min_periods=win).sum()
    s2 = (amt * amt).rolling(win, min_periods=win).sum()

    # Degenerate guard: denominator must be finite and strictly positive.
    denom = s1 * s1
    ok = np.isfinite(s1) & np.isfinite(s2) & (s1 > 0) & np.isfinite(denom)
    hhi = (s2 / denom).where(ok)

    sig = -hhi
    sig = sig.where(active)
    sig = sig.astype("float64")
    return sig
