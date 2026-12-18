import numpy as np
import pandas as pd


def _cs_z(df):
    mu = df.mean(axis=1)
    sd = df.std(axis=1).replace(0, np.nan)
    return df.sub(mu, axis=0).div(sd, axis=0)


def compute(d: dict) -> pd.DataFrame:
    close = d["hfq_close"]
    mask = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    mom = close.shift(20) / close.shift(240) - 1.0
    return _cs_z(mom.where(mask)).where(mask)
