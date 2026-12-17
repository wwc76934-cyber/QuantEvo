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
NEUTRALIZE = True    # industry/size-neutralized variant
ORTHOGONALIZE_VOL10 = True  # per-date residual on trailing 10d total vol


def _dsvol(close: pd.DataFrame) -> pd.DataFrame:
    ret = close.pct_change(fill_method=None)
    neg = ret.where(ret < 0.0)                       # keep only negative returns
    dsvol = neg.rolling(WINDOW, min_periods=MIN_NEG_OBS).std()
    return dsvol


def _neutralize(f: pd.DataFrame, d: dict) -> pd.DataFrame:
    """Per-date cross-sectional OLS residual on log float mv + industry dummies.
    Uses only same-date cross-section => causal. Fast numpy row loop."""
    mv = d["float_mv"]
    log_mv = np.log(mv.where(mv > 0))
    ind = d["industry_id"]
    arr_f = f.to_numpy(dtype=float)
    arr_mv = log_mv.to_numpy(dtype=float)
    arr_ind = ind.to_numpy(dtype=float)
    arr_out = np.full_like(arr_f, np.nan)
    n_rows = arr_f.shape[0]
    for i in range(n_rows):
        y = arr_f[i]
        xv = arr_mv[i]
        iv = arr_ind[i]
        m = ~(np.isnan(y) | np.isnan(xv) | np.isnan(iv))
        n = int(m.sum())
        if n < 30:
            continue
        yy = y[m]
        xv2 = xv[m]
        iv2 = iv[m]
        levels, codes = np.unique(iv2, return_inverse=True)
        k = len(levels)
        D = np.zeros((n, max(k - 1, 0)))
        for j in range(1, k):
            D[:, j - 1] = (codes == j).astype(float)
        X = np.column_stack([np.ones(n), xv2, D]) if k > 1 else np.column_stack([np.ones(n), xv2])
        beta, *_ = np.linalg.lstsq(X, yy, rcond=None)
        arr_out[i, np.where(m)[0]] = yy - X @ beta
    return pd.DataFrame(arr_out, index=f.index, columns=f.columns)


def _orth_vol10(f: pd.DataFrame, d: dict) -> pd.DataFrame:
    """Per-date cross-sectional residual of f on trailing 10d total vol (causal)."""
    ret = d["hfq_close"].pct_change(fill_method=None)
    vol10 = ret.rolling(10, min_periods=7).std()
    arr_f = f.to_numpy(dtype=float)
    arr_v = vol10.to_numpy(dtype=float)
    arr_out = np.full_like(arr_f, np.nan)
    for i in range(arr_f.shape[0]):
        y = arr_f[i]
        xv = arr_v[i]
        m = ~(np.isnan(y) | np.isnan(xv))
        n = int(m.sum())
        if n < 30:
            continue
        yy = y[m]
        X = np.column_stack([np.ones(n), xv[m]])
        beta, *_ = np.linalg.lstsq(X, yy, rcond=None)
        arr_out[i, np.where(m)[0]] = yy - X @ beta
    return pd.DataFrame(arr_out, index=f.index, columns=f.columns)


def compute(d: dict) -> pd.DataFrame:
    close = d["hfq_close"]
    f = -_dsvol(close)                                # negate: low downside vol => high factor
    active = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    f = f.where(active)
    if NEUTRALIZE:
        f = _neutralize(f, d)
        f = f.where(active)
    if ORTHOGONALIZE_VOL10:
        f = _orth_vol10(f, d)
        f = f.where(active)
    return f
