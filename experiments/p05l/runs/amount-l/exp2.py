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

_k_primary = compute
import numpy as np
import pandas as pd


def challenge(d, primary):
    """Matched discriminating control: does temporal concentration add
    information beyond the LEVEL of recent trading value?

    Same dates, same active mask, same 20-session window as the primary.
    We remove the cross-sectional level effect of recent trading value by
    regressing HHI20 on the log of the 20-session mean amount each day
    (with intercept) and keeping the residual.  If concentration is the
    driver the residual keeps a positive Rank IC; if the level of turnover
    explains everything the residual IC collapses toward zero.
    """
    amount = d["amount"]
    in_csi500 = d["in_csi500"]
    tradable = d["tradable"]

    active = (in_csi500 == 1) & (tradable == 1)
    active = active & amount.notna()

    amt = amount.where(active)

    win = 20
    s1 = amt.rolling(win, min_periods=win).sum()
    s2 = (amt * amt).rolling(win, min_periods=win).sum()

    denom = s1 * s1
    ok = np.isfinite(s1) & np.isfinite(s2) & (s1 > 0) & np.isfinite(denom)
    hhi = (s2 / denom).where(ok)

    # Level control: log of the 20-session mean amount (same window).
    lvl = np.log(s1 / win).where(ok)

    # Cross-sectional residual of HHI on the level, per date, with intercept.
    x = lvl.where(active)
    y = hhi.where(active)
    xm = x.mean(axis=1)
    ym = y.mean(axis=1)
    xc = x.sub(xm, axis=0)
    yc = y.sub(ym, axis=0)
    var = (xc * xc).sum(axis=1)
    cov = (xc * yc).sum(axis=1)
    beta = cov / var.where(var > 0)
    resid = yc - xc.mul(beta, axis=0)

    sig = -resid
    sig = sig.where(active)
    sig = sig.astype("float64")
    return sig

def compute(d):
    return challenge(d, _k_primary(d))
