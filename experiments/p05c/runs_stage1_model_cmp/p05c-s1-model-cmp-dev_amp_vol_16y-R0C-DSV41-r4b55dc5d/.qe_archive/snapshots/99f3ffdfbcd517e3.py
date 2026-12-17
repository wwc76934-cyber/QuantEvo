"""dev_amp_vol_16y — Tier 2.

Factor: negative 20-day mean intraday amplitude, cross-sectionally neutralized
against own close-to-close vol10, log float market cap, and PIT industry
fixed effects (per date, causal). This isolates the *range* component that is
incremental to realized close-to-close volatility.

    amp_t  = (hfq_high - hfq_low) / hfq_close
    amp20  = trailing 20-trading-day mean of amp
    vol10  = trailing 10-day std of daily close-to-close returns
    e20    = per-date OLS residual of amp20 on [1, log_float_mv, vol10, industry]
    factor = -e20

direction = +1. Strictly causal: trailing windows + same-date cross-section
only. No future shifts, no full-sample statistics. Inactive cells -> NaN.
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


def _neutralize(y, size, vol, ind) -> pd.DataFrame:
    out = pd.DataFrame(np.nan, index=y.index, columns=y.columns)
    log_size = np.log(size.where(size > 0))
    for t in y.index:
        row = y.loc[t]
        s = log_size.loc[t]
        v = vol.loc[t]
        g = ind.loc[t]
        valid = (row.notna() & s.notna() & v.notna() & g.notna()
                 & np.isfinite(row) & np.isfinite(s) & np.isfinite(v))
        if int(valid.sum()) < 20:
            continue
        yv = row[valid].to_numpy(dtype=float)
        sv = s[valid].to_numpy(dtype=float)
        vv = v[valid].to_numpy(dtype=float)
        gv = g[valid].to_numpy(dtype=float)
        dummies = pd.get_dummies(gv, drop_first=True).to_numpy(dtype=float)
        X = np.column_stack([np.ones(len(yv)), sv, vv, dummies])
        beta, *_ = np.linalg.lstsq(X, yv, rcond=None)
        out.loc[t, valid[valid].index] = yv - X @ beta
    return out


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    close = d["hfq_close"].replace(0.0, np.nan)
    amp20 = _amp20(d)
    ret = close.pct_change()
    vol10 = ret.rolling(window=10, min_periods=5).std()
    active = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    resid = _neutralize(amp20, d["float_mv"], vol10, d["industry_id"])
    factor = -resid
    factor = factor.fillna(-amp20)  # causal fallback where neutralization skipped
    return factor.where(active)
