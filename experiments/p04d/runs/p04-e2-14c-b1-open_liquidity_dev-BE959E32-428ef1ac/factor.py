import os

import numpy as np
import pandas as pd


def _liq_stab(data):
    """LIQ-STAB: instability of trading liquidity.

    Daily liquidity-flow change d_t = log(amount_t) - log(amount_{t-1}), computed
    only on observed (non-NaN, positive) amounts. Factor = rolling std of d over
    the past 20 days (min 8 valid observations). No imputation; gaps stay NaN.

    Interpretation: high value = erratic traded-dollar flow (sudden surges and
    dry-ups) = speculative-attention crowding -> expected LOWER 5-day returns
    (assigned direction -1).
    """
    amount = data["amount"]
    log_amt = np.log(amount.where(amount > 0))
    dlog = log_amt - log_amt.shift(1)
    instab = dlog.rolling(20, min_periods=8).std()
    return instab.astype(float).replace([np.inf, -np.inf], np.nan)


def _baselines(data):
    close = data["hfq_close"]
    ret1 = close.pct_change()
    ret5 = close.pct_change(5)                      # reversal baseline
    vol20 = ret1.rolling(20, min_periods=10).std()  # volatility baseline
    return ret5.astype(float), vol20.astype(float).replace([np.inf, -np.inf], np.nan)


def _xsec_resid(y, X):
    """Per-day cross-sectional OLS residual of y on each frame in X (on ranks).

    For each date (row), regress y across instruments on the columns of X with
    an intercept, and return the residual. Implemented with numpy row-wise so
    that shared instrument column labels never create duplicate columns.
    """
    yr = y.rank(axis=1).values.astype(float)
    Xv = [x.rank(axis=1).values.astype(float) for x in X]
    n = ~np.isnan(yr)
    for a in Xv:
        n &= ~np.isnan(a)
    Y = np.where(n, yr, np.nan)
    Xs = [np.where(n, a, np.nan) for a in Xv]

    def rowmean(a):
        with np.errstate(all="ignore"):
            return np.nanmean(a, axis=1, keepdims=True)

    Yc = Y - rowmean(Y)                       # intercept absorbed per date
    Xc = [a - rowmean(a) for a in Xs]
    with np.errstate(all="ignore"):
        S11 = np.nansum(Xc[0] * Xc[0], axis=1)
        S22 = np.nansum(Xc[1] * Xc[1], axis=1)
        S12 = np.nansum(Xc[0] * Xc[1], axis=1)
        S1y = np.nansum(Xc[0] * Yc, axis=1)
        S2y = np.nansum(Xc[1] * Yc, axis=1)
        det = S11 * S22 - S12 * S12
        safe = np.abs(det) > 1e-9
        b1 = np.where(safe, (S22 * S1y - S12 * S2y) / np.where(safe, det, 1.0), 0.0)
        b2 = np.where(safe, (S11 * S2y - S12 * S1y) / np.where(safe, det, 1.0), 0.0)
        resid = Yc - Xc[0] * b1[:, None] - Xc[1] * b2[:, None]
    out = np.where(n, resid, np.nan)
    return pd.DataFrame(out, index=y.index, columns=y.columns)


def compute(data):
    """LIQ-STAB: instability of trading liquidity (final submitted definition).

    Rolling 20-day std of daily log changes in traded amount, computed only on
    observed (non-NaN, positive) amounts; min 8 valid observations; no imputation.
    High value = erratic traded-dollar flow (sudden surges/dry-ups) = speculative
    attention crowding -> expected LOWER 5-day returns (assigned direction -1).

    Note: an orthogonalized variant (residual after per-day rank regression on
    5d reversal and 20d volatility) was scored separately during research; see
    report.md. The submitted factor is the raw definition below.
    """
    return _liq_stab(data)
