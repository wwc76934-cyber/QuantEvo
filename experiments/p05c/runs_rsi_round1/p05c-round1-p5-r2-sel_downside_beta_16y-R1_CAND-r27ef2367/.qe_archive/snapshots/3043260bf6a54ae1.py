"""Downside semi-volatility factor (60d), Tier 2 incremental study.

factor = -std(negative daily returns over trailing 60 trading days)
Direction +1: lower downside semi-volatility predicts HIGHER 5-day returns.

Strictly causal: rolling trailing window only, no future shifts, no
full-sample normalization. Masked to active universe.
"""

import numpy as np
import pandas as pd

WINDOW = 60          # trailing trading days
MIN_NEG_OBS = 20     # min negative-return observations in window
NEUTRALIZE = False   # set True for industry/size-neutralized variant


def _dsvol(close: pd.DataFrame) -> pd.DataFrame:
    ret = close.pct_change(fill_method=None)
    neg = ret.where(ret < 0.0)                       # keep only negative returns
    dsvol = neg.rolling(WINDOW, min_periods=MIN_NEG_OBS).std()
    return dsvol


def _neutralize(f: pd.DataFrame, d: dict) -> pd.DataFrame:
    """Per-date cross-sectional OLS residual on log float mv + industry dummies.
    Uses only same-date cross-section => causal."""
    mv = d["float_mv"]
    log_mv = np.log(mv.where(mv > 0))
    ind = d["industry_id"]
    out = f.copy()
    dates = f.index
    for dt in dates:
        y = f.loc[dt]
        x_mv = log_mv.loc[dt]
        x_ind = ind.loc[dt]
        m = y.notna() & x_mv.notna() & x_ind.notna()
        if m.sum() < 30:
            out.loc[dt] = np.nan
            continue
        yy = y[m].to_numpy()
        xv = x_mv[m].to_numpy()
        iv = x_ind[m].to_numpy()
        # design: const, log_mv, industry dummies (drop first level)
        levels = np.unique(iv)
        cols = [np.ones_like(xv), xv]
        for lv in levels[1:]:
            cols.append((iv == lv).astype(float))
        X = np.column_stack(cols)
        beta, *_ = np.linalg.lstsq(X, yy, rcond=None)
        resid = yy - X @ beta
        out.loc[dt, m[m].index] = resid
    return out


def compute(d: dict) -> pd.DataFrame:
    close = d["hfq_close"]
    f = -_dsvol(close)                                # negate: low downside vol => high factor
    active = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    f = f.where(active)
    if NEUTRALIZE:
        f = _neutralize(f, d)
        f = f.where(active)
    return f
