"""Low-turnover x momentum research factor (CSI500, strictly causal).

V2: standalone 12-1 momentum leg.
"""
import numpy as np
import pandas as pd


def _cs_z(df: pd.DataFrame) -> pd.DataFrame:
    mu = df.mean(axis=1)
    sd = df.std(axis=1).replace(0, np.nan)
    return df.sub(mu, axis=0).div(sd, axis=0)


def compute(d: dict) -> pd.DataFrame:
    close = d["hfq_close"]
    in500 = d["in_csi500"]
    trad = d["tradable"]
    active = (in500 == 1) & (trad == 1)

    # 12-1 momentum: return from t-250 to t-20 (skip most recent month)
    mom = close.shift(20) / close.shift(250) - 1.0
    score = _cs_z(mom)
    return score.where(active)
