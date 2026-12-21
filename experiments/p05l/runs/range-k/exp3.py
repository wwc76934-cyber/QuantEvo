import numpy as np
import pandas as pd

STRATEGY = {"top_k": 50, "frequency": "biweekly"}


def compute(d):
    high = d["hfq_high"].astype("float64")
    low = d["hfq_low"].astype("float64")
    close = d["hfq_close"].astype("float64")
    prev_close = close.shift(1)
    prev_close = prev_close.where(prev_close > 0)
    rng = (high - low) / prev_close
    rng = rng.clip(lower=0.0)

    short = rng.rolling(5, min_periods=5).mean()
    long = rng.rolling(60, min_periods=40).mean()
    long = long.where(long > 0)
    sig = short / long - 1.0

    mask = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    sig = sig.where(mask)
    sig = sig.replace([np.inf, -np.inf], np.nan)
    return sig.astype("float64")
