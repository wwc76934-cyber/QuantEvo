# factor.py — dev_multileg_strat_16y (Tier 4, CSI500, direction +1)
# Multi-leg low-turnover index-enhancement signal.
# Families: T = turnover/attention (relative turnover cooling),
#           M = momentum (6-1 intermediate-horizon drift),
#           V = volatility (low-vol anomaly, -vol20).
# All computations are strictly causal: rolling/past windows only, and
# cross-sectional z-scores use ONLY the same-date cross-section.
# Inactive cells (in_csi500 != 1 or tradable != 1) are returned as NaN.

import os

import numpy as np
import pandas as pd

EPS = 1e-12


def _mask(d):
    """Valid active universe: CSI500 member and tradable on date t."""
    return (d["in_csi500"] == 1) & (d["tradable"] == 1)


def _cs_z(df, m):
    """Same-date cross-sectional z-score, masked to the active universe."""
    x = df.where(m)
    mu = x.mean(axis=1)
    sd = x.std(axis=1).replace(0.0, np.nan)
    return x.sub(mu, axis=0).div(sd, axis=0)


def _daily_ret(close):
    return close / close.shift(1) - 1.0


# ----------------------------- legs ---------------------------------------

def leg_turnover(d):
    """H1: relative turnover cooling. log(turn5/turn120) < 0 -> buy (+1)."""
    turn = d["turn"]
    t5 = turn.rolling(5, min_periods=3).mean()
    t120 = turn.rolling(120, min_periods=60).mean()
    ratio = np.log(t5 + EPS) - np.log(t120 + EPS)
    return -ratio


def leg_momentum(d):
    """H2: 6-1 momentum: close[t-20] / close[t-130] - 1 (skips last month)."""
    close = d["hfq_close"]
    return close.shift(20) / close.shift(130) - 1.0


def leg_lowvol(d):
    """H3: low-vol anomaly: -std(daily returns, 20d)."""
    r1 = _daily_ret(d["hfq_close"])
    vol20 = r1.rolling(20, min_periods=15).std()
    return -vol20


# --------------------------- composites -----------------------------------

def _combine(d, legs):
    m = _mask(d)
    zs = [_cs_z(fn(d), m) for fn in legs]
    out = sum(z.fillna(0.0) for z in zs)
    valid = zs[0].notna()
    for z in zs[1:]:
        valid = valid | z.notna()
    out = out.where(valid)
    return out.where(m)


_LEG_MAP = {
    "turnover": [leg_turnover],
    "momentum": [leg_momentum],
    "lowvol": [leg_lowvol],
    "turn_mom": [leg_turnover, leg_momentum],
    "turn_vol": [leg_turnover, leg_lowvol],
    "composite": [leg_turnover, leg_lowvol],
    "composite3": [leg_turnover, leg_momentum, leg_lowvol],
}


def compute(d):
    """Return the selected signal (default: 3-leg composite)."""
    name = os.environ.get("FACTOR_LEG", "composite3")
    legs = _LEG_MAP[name]
    return _combine(d, legs)
