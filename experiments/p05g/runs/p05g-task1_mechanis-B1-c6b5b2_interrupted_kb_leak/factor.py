"""E2: standalone 12-1 skip momentum (pre-registered H2).

score = close_{t-20} / close_{t-250} - 1, cross-sectionally rank-normalized.
Strictly causal: only trailing prices, no future shifts.
"""
import numpy as np
import pandas as pd


def _rank_z(df: pd.DataFrame) -> pd.DataFrame:
    r = df.rank(axis=1, pct=True)
    mu = r.mean(axis=1)
    sd = r.std(axis=1).replace(0, np.nan)
    return r.sub(mu, axis=0).div(sd, axis=0)


def compute(d: dict) -> pd.DataFrame:
    close = d["hfq_close"].astype(float)
    active = (d["in_csi500"] == 1) & (d["tradable"] == 1)

    p_skip = close.shift(20)     # price 20 trading days ago
    p_long = close.shift(250)    # price 250 trading days ago
    mom = p_skip / p_long - 1.0

    score = mom.where(active)
    out = _rank_z(score)
    return out.where(active)
