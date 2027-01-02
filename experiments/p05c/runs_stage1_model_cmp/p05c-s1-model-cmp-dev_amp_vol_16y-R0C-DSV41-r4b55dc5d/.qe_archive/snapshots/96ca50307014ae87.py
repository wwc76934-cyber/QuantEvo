"""dev_amp_vol_16y — Tier 2.

Factor: negative 20-day mean intraday amplitude, cross-sectionally neutralized
against log float market cap and PIT industry fixed effects (per date, causal).

    amp_t  = (hfq_high - hfq_low) / hfq_close
    amp20  = trailing 20-trading-day mean of amp
    e20    = cross-sectional residual of amp20 on [1, log_float_mv, industry_dummies]
    factor = -e20

direction = +1 (higher factor == lower abnormal intraday amplitude == expected
higher forward return). Strictly causal: trailing rolling window + same-date
cross-section only. No future shifts, no full-sample statistics.
Inactive cells -> NaN.
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def _amp20(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    high = d["hfq_high"]
    low = d["hfq_low"]
    close = d["hfq_close"].replace(0.0, np.nan)
    amp = (high - low) / close
    return amp.rolling(window=20, min_periods=10).mean()


def _neutralize(y: pd.DataFrame, size: pd.DataFrame, ind: pd.DataFrame) -> pd.DataFrame:
    """Per-date OLS residual of y on intercept + log size + industry dummies."""
    out = pd.DataFrame(np.nan, index=y.index, columns=y.columns)
    log_size = np.log(size.where(size > 0))
    for t in y.index:
        row = y.loc[t]
        s = log_size.loc[t]
        g = ind.loc[t]
        valid = row.notna() & s.notna() & g.notna() & np.isfinite(row) & np.isfinite(s)
        if int(valid.sum()) < 20:
            continue
        yv = row[valid].to_numpy(dtype=float)
        sv = s[valid].to_numpy(dtype=float)
        gv = g[valid].to_numpy(dtype=float)
        dummies = pd.get_dummies(gv, drop_first=True).to_numpy(dtype=float)
        X = np.column_stack([np.ones(len(yv)), sv, dummies])
        beta, *_ = np.linalg.lstsq(X, yv, rcond=None)
        resid = yv - X @ beta
        out.loc[t, valid[valid].index] = resid
    return out


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    amp20 = _amp20(d)
    active = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    resid = _neutralize(amp20, d["float_mv"], d["industry_id"])
    factor = -resid
    factor = factor.where(active)
    # if neutralization was skipped for a date, fall back to raw amp20 (still causal)
    fallback = -amp20
    factor = factor.fillna(fallback)
    return factor.where(active)
