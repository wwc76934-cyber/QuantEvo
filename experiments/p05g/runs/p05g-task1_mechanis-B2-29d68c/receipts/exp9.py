"""Interaction-only: z(low_turn * mom) - the conditional 'quiet winner' signal. Causal."""
import numpy as np
import pandas as pd


def _cs_z(df):
    mu = df.mean(axis=1)
    sd = df.std(axis=1).replace(0, np.nan)
    return df.sub(mu, axis=0).div(sd, axis=0)


def compute(d):
    close = d["hfq_close"]; turn = d["turn"]
    active = ((d["in_csi500"] == 1) & (d["tradable"] == 1)).fillna(False)
    low_turn = -turn.rolling(60, min_periods=40).mean()
    mom = close.shift(20) / close.shift(250) - 1.0
    z_lt = _cs_z(low_turn); z_mom = _cs_z(mom)
    return _cs_z(z_lt * z_mom).where(active)
