import numpy as np
import pandas as pd


def compute(d):
    high = d["hfq_high"].astype("float64")
    low = d["hfq_low"].astype("float64")
    close = d["hfq_close"].astype("float64")
    op = d["hfq_open"].astype("float64")

    rng = high - low
    top = np.maximum(op, close)
    shadow = (high - top) / rng.where(rng > 0)
    shadow = shadow.clip(0.0, 1.0)

    # 20-day trailing mean of the daily upper-shadow ratio (causal, as-of t)
    us20 = shadow.rolling(20, min_periods=20).mean()

    mask = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    out = us20.where(mask)
    out = out.replace([np.inf, -np.inf], np.nan)
    return out.astype("float64")
