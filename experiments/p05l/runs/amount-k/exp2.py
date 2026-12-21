import numpy as np
import pandas as pd

def compute(d):
    turn = d["turn"].astype("float64")
    active = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    # 20-session window ending at t (inclusive), causal
    w = turn.rolling(20, min_periods=20).sum()
    w2 = (turn * turn).rolling(20, min_periods=20).sum()
    # HHI = sum p_s^2 = sum x_s^2 / (sum x)^2 ; guard denominator
    denom = w * w
    hhi = w2 / denom.where(denom > 0)
    hhi = hhi.where(np.isfinite(hhi))
    # negative HHI: evenly spread turnover -> higher value
    f = -hhi
    f = f.where(active)
    f = f.astype("float64")
    return f

_k_primary = compute
import numpy as np
import pandas as pd

def challenge(d, primary):
    # Matched control: turnover LEVEL over the same 20-session window, same mask.
    # challenge = -zscore(mean_20(turn)) cross-sectionally within the primary's valid mask,
    # so expected sign is positive like the primary. Tests whether the primary's
    # predictive content is merely a turnover-level proxy rather than temporal shape.
    turn = d["turn"].astype("float64")
    lvl = turn.rolling(20, min_periods=20).mean()
    mask = primary.notna() & lvl.notna() & np.isfinite(lvl)
    x = lvl.where(mask)
    mu = x.mean(axis=1)
    sd = x.std(axis=1, ddof=1)
    z = x.sub(mu, axis=0).div(sd.where(sd > 0), axis=0)
    c = -z
    c = c.where(mask & np.isfinite(c)).astype("float64")
    return c

def compute(d):
    return challenge(d, _k_primary(d))
