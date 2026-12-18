"""H1: Fundamental-Quality Anchored Valuation (Value x Quality) composite.

Strictly causal: every transform is a per-date cross-sectional operation on
information available at that date (no future shifts, no full-sample stats).
"""
import numpy as np
import pandas as pd


def _cs_rank_z(df: pd.DataFrame) -> pd.DataFrame:
    """Per-date cross-sectional rank -> normal-ish z (causal, no lookahead)."""
    r = df.rank(axis=1, pct=True)
    # map (0,1) -> z via inverse normal CDF, clipped to avoid inf
    r = r.clip(1e-4, 1 - 1e-4)
    from scipy.stats import norm
    return pd.DataFrame(norm.ppf(r.values), index=df.index, columns=df.columns)


def _winsor_z(df: pd.DataFrame, lo=0.01, hi=0.99) -> pd.DataFrame:
    """Per-date cross-sectional winsorize + z-score (causal)."""
    q = df.quantile([lo, hi], axis=1).T
    lo_v = q[lo].values[:, None]
    hi_v = q[hi].values[:, None]
    x = df.values.copy()
    x = np.where(np.isnan(x), np.nan, np.clip(x, lo_v, hi_v))
    mu = np.nanmean(x, axis=1, keepdims=True)
    sd = np.nanstd(x, axis=1, keepdims=True)
    sd = np.where(sd == 0, np.nan, sd)
    z = (x - mu) / sd
    return pd.DataFrame(z, index=df.index, columns=df.columns)


def compute(d: dict) -> pd.DataFrame:
    close = d["hfq_close"]
    in_u = d["in_csi500"].fillna(0) == 1
    trad = d["tradable"].fillna(0) == 1
    active = in_u & trad

    def pos(x):
        return x.where(x > 0)

    # --- Value leg: cheap = high score (negative log of valuation multiples) ---
    pe = pos(d["pe_ttm"])
    pb = pos(d["pb_mrq"])
    ps = pos(d["ps_ttm"])
    v_pe = -np.log(pe)
    v_pb = -np.log(pb)
    v_ps = -np.log(ps)

    # --- Quality leg ---
    roe = d["roe"]
    gm = d["gross_margin"]
    npy = d["np_yoy"]
    cfo = d["cfo_per_share"]

    parts = [v_pe, v_pb, v_ps, roe, gm, npy, cfo]
    zs = []
    for p in parts:
        p = p.where(active)
        zs.append(_winsor_z(p))

    score = sum(zs) / len(zs)
    score = score.where(active)
    # require at least 3 non-nan components to avoid degenerate rows
    cnt = sum(p.where(active).notna().astype(float) for p in parts)
    score = score.where(cnt >= 3)
    return score
