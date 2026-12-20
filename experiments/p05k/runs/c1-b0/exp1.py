"""Primary factor: negative abnormal turnover (turnover surge) in dynamic CSI 500.

factor = -(mean(turn, 5d) / mean(turn, 60d) - 1), cross-sectionally z-scored
within the active universe on each date. Causal, vectorized.
"""
import numpy as np
import pandas as pd


def _zscore(df):
    mu = df.mean(axis=1)
    sd = df.std(axis=1, ddof=0)
    sd = sd.replace(0.0, np.nan)
    return df.sub(mu, axis=0).div(sd, axis=0)


def compute(d):
    turn = d["turn"].astype("float64")
    turn = turn.where(turn > 0)
    ma5 = turn.rolling(5, min_periods=5).mean()
    ma60 = turn.rolling(60, min_periods=60).mean()
    abturn = ma5 / ma60 - 1.0
    raw = -abturn
    mask = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    raw = raw.where(mask)
    z = _zscore(raw)
    z = z.where(mask)
    z = z.astype("float64")
    return z
