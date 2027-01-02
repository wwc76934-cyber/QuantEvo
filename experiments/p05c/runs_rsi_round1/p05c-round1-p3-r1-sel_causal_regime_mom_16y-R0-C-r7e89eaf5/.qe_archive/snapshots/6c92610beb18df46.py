"""V2: continuous causal blend - mom * w, w = 1 - causal expanding vol percentile."""
import numpy as np
import pandas as pd

def compute(d):
    close = d["hfq_close"]
    ret = close / close.shift(1) - 1
    mask = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    mkt = ret.where(mask).mean(axis=1)
    mv = mkt.rolling(252, min_periods=60).std()
    pct = mv.expanding(min_periods=60).apply(lambda x: (x[-1] >= x).mean(), raw=True)
    w = (1.0 - pct).clip(0.0, 1.0).to_numpy()[:, None]
    mom = close.shift(20) / close.shift(120) - 1
    return (mom * np.broadcast_to(w, mask.shape)).where(mask)
