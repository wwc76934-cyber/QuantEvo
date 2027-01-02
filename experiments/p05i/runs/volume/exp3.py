import numpy as np
import pandas as pd


def compute(d):
    turn = d["turn"].astype("float64")
    turn = turn.where(turn > 0)
    # causal 60-day own-history mean of turnover (min 40 obs)
    base = turn.rolling(60, min_periods=40).mean()
    rel = turn / base
    # persistence: average relative activity excess over last 20 days
    persist = (rel - 1.0).rolling(20, min_periods=15).mean()
    # consistency: fraction of last 20 days with relative turnover above own norm
    consist = (rel > 1.0).astype("float64").where(rel.notna()).rolling(20, min_periods=15).mean()
    score = persist * consist
    # cross-sectional z-score within active universe
    mask = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    s = score.where(mask)
    mu = s.mean(axis=1)
    sd = s.std(axis=1, ddof=0)
    z = s.sub(mu, axis=0).div(sd.replace(0, np.nan), axis=0)
    z = z.where(mask)
    z = z.reindex(index=d["turn"].index, columns=d["turn"].columns)
    return z.astype("float64")
