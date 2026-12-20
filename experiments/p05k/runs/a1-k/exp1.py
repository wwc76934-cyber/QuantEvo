import numpy as np
import pandas as pd

STRATEGY = {"top_k": 50, "frequency": "biweekly"}


def compute(d):
    high = d["hfq_high"].astype("float64")
    low = d["hfq_low"].astype("float64")
    close = d["hfq_close"].astype("float64")
    open_ = d["hfq_open"].astype("float64")
    rng = high - low
    upper = high - np.maximum(open_, close)
    ratio = upper / rng.where(rng > 0)
    ratio = ratio.clip(lower=0.0, upper=1.0)
    shadow5 = ratio.rolling(5, min_periods=5).mean()
    factor = -shadow5
    mask = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    factor = factor.where(mask)
    return factor.astype("float64")
