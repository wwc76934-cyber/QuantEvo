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
