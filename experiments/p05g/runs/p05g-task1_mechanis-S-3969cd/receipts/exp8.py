import numpy as np
import pandas as pd


def _cs_z(df):
    mu = df.mean(axis=1)
    sd = df.std(axis=1).replace(0, np.nan)
    return df.sub(mu, axis=0).div(sd, axis=0)


def compute(d: dict) -> pd.DataFrame:
    close = d["hfq_close"]
    turn = d["turn"]
    mask = (d["in_csi500"] == 1) & (d["tradable"] == 1)

    turn60 = turn.rolling(60, min_periods=40).mean()
    low_turn = -turn60
    mom = close.shift(20) / close.shift(240) - 1.0

    z_turn = _cs_z(low_turn.where(mask))
    z_mom = _cs_z(mom.where(mask))

    # Conditional interaction: momentum only within low-turnover names.
    # Low-turnover tercile indicator (row-wise rank) gates momentum.
    rank_turn = low_turn.where(mask).rank(axis=1, pct=True)
    gate = (rank_turn >= 2.0 / 3.0).astype(float)  # top tercile = lowest turnover
    cond = z_mom * gate
    return _cs_z(cond.where(mask)).where(mask)
