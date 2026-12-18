"""Falsification control: momentum residualized on low-turnover (causal, per-date OLS)."""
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
    # per-date OLS: z_mom = a + b*z_lt + resid ; resid is the momentum orthogonal to low-turnover
    cov = (z_lt * z_mom).mean(axis=1)
    var = (z_lt * z_lt).mean(axis=1).replace(0, np.nan)
    beta = cov / var
    resid = z_mom.sub(z_lt.mul(beta, axis=0), axis=0)
    return _cs_z(resid).where(active)
