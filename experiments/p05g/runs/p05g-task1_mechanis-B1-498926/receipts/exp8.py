"""Low-turnover x momentum research factor (CSI500, strictly causal).

V4: interaction combination — additive legs plus a low-turnover x momentum interaction term.
"""
import numpy as np
import pandas as pd


def _cs_z(df: pd.DataFrame) -> pd.DataFrame:
    mu = df.mean(axis=1)
    sd = df.std(axis=1).replace(0, np.nan)
    return df.sub(mu, axis=0).div(sd, axis=0)


def compute(d: dict) -> pd.DataFrame:
    close = d["hfq_close"]
    turn = d["turn"]
    in500 = d["in_csi500"]
    trad = d["tradable"]
    active = (in500 == 1) & (trad == 1)

    turn60 = turn.rolling(60, min_periods=40).mean()
    low_turn = -turn60
    mom = close.shift(20) / close.shift(250) - 1.0

    z_lt = _cs_z(low_turn)
    z_mom = _cs_z(mom)
    inter = _cs_z(z_lt * z_mom)
    score = (z_lt + z_mom + inter) / 3.0
    return score.where(active)
