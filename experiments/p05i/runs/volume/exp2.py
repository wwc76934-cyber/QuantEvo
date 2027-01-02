import numpy as np
import pandas as pd


def compute(d):
    turn = d["turn"].astype("float64")
    turn = turn.where(turn > 0)
    # causal own-history relative turnover: 60-day mean baseline
    base = turn.rolling(60, min_periods=40).mean()
    rel = turn / base
    # persistence: 20-day average relative activity excess
    persist = (rel - 1.0).rolling(20, min_periods=15).mean()
    # consistency: share of last 20 days with activity above own norm
    above = (rel > 1.0).astype("float64").where(rel.notna())
    consist = above.rolling(20, min_periods=15).mean()
    score = persist * consist

    mask = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    s = score.where(mask)

    # recent realized volatility (10-day) of close-to-close returns, causal
    close = d["hfq_close"].astype("float64")
    ret = close.pct_change(fill_method=None)
    vol10 = ret.rolling(10, min_periods=8).std()

    # one-variable cross-sectional OLS residualization of score on vol10
    x = vol10.where(mask)
    y = s
    valid = y.notna() & x.notna()
    xv = x.where(valid)
    yv = y.where(valid)
    xm = xv.mean(axis=1)
    ym = yv.mean(axis=1)
    xc = xv.sub(xm, axis=0)
    yc = yv.sub(ym, axis=0)
    cov = (xc * yc).sum(axis=1)
    var = (xc * xc).sum(axis=1)
    beta = cov / var.replace(0, np.nan)
    resid = yc.sub(xc.mul(beta, axis=0), axis=0)
    resid = resid.where(valid)

    # cross-sectional z-score of residual
    mu = resid.mean(axis=1)
    sd = resid.std(axis=1, ddof=0)
    z = resid.sub(mu, axis=0).div(sd.replace(0, np.nan), axis=0)
    z = z.where(mask)
    z = z.reindex(index=d["turn"].index, columns=d["turn"].columns)
    return z.astype("float64")
