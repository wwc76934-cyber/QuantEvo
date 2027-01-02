import numpy as np
import pandas as pd

def compute(d):
    turn = d["turn"].astype("float64")
    # causal rolling means; min_periods guards
    s5 = turn.rolling(5, min_periods=3).mean()
    s60 = turn.rolling(60, min_periods=40).mean()
    base = s60.where(s60 > 0)
    shock = s5 / base - 1.0
    sig = -shock
    sig = sig.replace([np.inf, -np.inf], np.nan)
    return sig.astype("float64")
