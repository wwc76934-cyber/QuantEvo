"""Volatility-conditioned short-term reversal (pre-registered, direction +1).

Signal at day t (decided at the t close, leak-free):
    ret5  = close_t / close_{t-5} - 1            (5-day past return, hfq)
    vol20 = std of the last 20 daily returns     (trailing, min 15 obs)
    s_t   = zscore(-ret5) * zscore(vol20)        (cross-sectional rank z-scores)

Positive signal = high-volatility recent loser (reversal amplified by vol).
Forward horizon used by the evaluator: open(t+6)/open(t+1) - 1 -> no overlap with
information at t. No imputation: any missing input leaves NaN.
"""
import numpy as np
import pandas as pd


def _xsz(df: pd.DataFrame, min_obs: int = 20) -> pd.DataFrame:
    """Cross-sectional rank z-score per row (robust to outliers), NaN-aware."""
    r = df.rank(axis=1, pct=True)
    cnt = r.count(axis=1)
    mean = r.mean(axis=1)
    std = r.std(axis=1)
    ok = (cnt >= min_obs) & (std > 0)
    z = r.sub(mean, axis=0).div(std, axis=0)
    return z.where(ok, np.nan)


def compute(data: dict) -> pd.DataFrame:
    close = data["hfq_close"]

    # 5-day past return, strictly known at t close.
    ret5 = close / close.shift(5) - 1

    # Trailing 20-day volatility of daily returns (min 15 of 20 observations).
    ret1 = close.pct_change(fill_method=None)
    vol20 = ret1.rolling(20, min_periods=15).std()

    # Membership / tradability masks (1 = yes; NaN treated as not usable).
    def _mask(key):
        m = data.get(key)
        if m is None:
            return None
        return m == 1

    valid = ret5.notna() & vol20.notna() & close.notna()
    for key in ("tradable", "in_csi500"):
        m = _mask(key)
        if m is not None:
            valid = valid & m.fillna(False)

    z_rev = _xsz(-ret5.where(valid))
    z_vol = _xsz(vol20.where(valid))

    sig = z_rev * z_vol
    return sig.where(valid)
