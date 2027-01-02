"""Composite low-turnover factor: lowturn60 + value_ep + quality_roe (direction +1).

Strictly causal: only trailing windows (shift-free), per-date cross-sectional z-scores,
no full-sample statistics. Masked to in_csi500==1 & tradable==1; NaN elsewhere.
NaN-robust combination: mean of available component z-scores per cell.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

_UNIVERSE = ("in_csi500", "tradable")


def _mask(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    uni = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    return uni.astype(float).replace(0.0, np.nan)


def _xzs(df: pd.DataFrame) -> pd.DataFrame:
    """Cross-sectional z-score per date (uses only same-date info)."""
    mu = df.mean(axis=1)
    sd = df.std(axis=1, ddof=1)
    sd = sd.replace(0.0, np.nan)
    return df.sub(mu, axis=0).div(sd, axis=0)


def _lowturn60(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    m = _mask(d)
    turn = d["turn"] * m
    avg = turn.rolling(60, min_periods=30).mean()
    return _xzs(-avg) * m


def _value_ep(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    m = _mask(d)
    pe = d["pe_ttm"] * m
    ep = 1.0 / pe
    ep = ep.clip(-1.0 / 3.0, 1.0 / 3.0)  # bound near-zero / negative PE
    ep_s = ep.rolling(20, min_periods=10).mean()  # mild smoothing, trailing only
    return _xzs(ep_s) * m


def _quality_roe(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    m = _mask(d)
    roe = d["roe"] * m
    roe_s = roe.rolling(60, min_periods=20).mean()  # trailing smoothing of PIT quarterly ROE
    return _xzs(roe_s) * m


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    m = _mask(d)
    comps = [_lowturn60(d), _value_ep(d), _quality_roe(d)]
    stack = pd.concat(comps, keys=["a", "b", "c"])  # (3, dates, stocks)
    cnt = stack.notna().groupby(level=0).sum().sum(axis=0)  # not used; keep simple below
    del cnt
    arr = np.stack([c.values for c in comps])  # (3, T, N)
    valid = ~np.isnan(arr)
    any_valid = valid.any(axis=0)
    with np.errstate(invalid="ignore"):
        mean_vals = np.where(any_valid, np.nansum(arr, axis=0) / np.maximum(valid.sum(axis=0), 1), np.nan)
    out = pd.DataFrame(mean_vals, index=comps[0].index, columns=comps[0].columns)
    return out * m
