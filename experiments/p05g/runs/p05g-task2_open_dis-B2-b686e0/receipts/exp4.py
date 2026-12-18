"""H3: Fundamental-improvement (quality momentum) composite.

Signal = per-date cross-sectional z-score of trailing fundamental *changes*
(4-quarter / ~250 trading-day change) plus the earnings-growth level:
    z(dROE) + z(dGrossMargin) + z(np_yoy) + z(dCFO_per_share)
Strictly causal: all changes are trailing (positive shifts only), all
standardization is per-date cross-sectional.
"""
import numpy as np
import pandas as pd


def _winsor_z(df: pd.DataFrame, lo=0.01, hi=0.99) -> pd.DataFrame:
    q = df.quantile([lo, hi], axis=1).T
    lo_v = q[lo].values[:, None]
    hi_v = q[hi].values[:, None]
    x = df.values.copy()
    x = np.where(np.isnan(x), np.nan, np.clip(x, lo_v, hi_v))
    mu = np.nanmean(x, axis=1, keepdims=True)
    sd = np.nanstd(x, axis=1, keepdims=True)
    sd = np.where(sd == 0, np.nan, sd)
    return pd.DataFrame((x - mu) / sd, index=df.index, columns=df.columns)


def compute(d: dict) -> pd.DataFrame:
    in_u = d["in_csi500"].fillna(0) == 1
    trad = d["tradable"].fillna(0) == 1
    active = in_u & trad

    L = 250  # ~4 quarters of trading days

    def chg(x):
        return x - x.shift(L)

    parts = [
        chg(d["roe"]),
        chg(d["gross_margin"]),
        d["np_yoy"],
        chg(d["cfo_per_share"]),
    ]
    zs = [_winsor_z(p.where(active)) for p in parts]
    score = sum(zs) / len(zs)
    cnt = sum(p.where(active).notna().astype(float) for p in parts)
    score = score.where(active & (cnt >= 2))
    return score
