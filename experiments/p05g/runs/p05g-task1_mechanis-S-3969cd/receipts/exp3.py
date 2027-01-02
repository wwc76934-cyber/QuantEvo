import numpy as np
import pandas as pd


def _cs_z(df):
    mu = df.mean(axis=1)
    sd = df.std(axis=1).replace(0, np.nan)
    return df.sub(mu, axis=0).div(sd, axis=0)


def compute(d: dict) -> pd.DataFrame:
    turn = d["turn"]
    mask = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    turn60 = turn.rolling(60, min_periods=40).mean()
    low_turn = -turn60
    return _cs_z(low_turn.where(mask)).where(mask)
