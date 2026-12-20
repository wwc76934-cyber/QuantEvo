import numpy as np
import pandas as pd

def compute(d):
    vol = d['volume'].astype('float64')
    ret5 = (d['hfq_close'].astype('float64') /
            d['hfq_close'].astype('float64').shift(5) - 1.0)
    active = (d['in_csi500'] == 1) & (d['tradable'] == 1)

    # five daily relative volume changes, causal
    rel = vol / vol.shift(1) - 1.0
    rel = rel.where(np.isfinite(rel))
    sig = rel.rolling(5, min_periods=5).mean()

    mask = active & np.isfinite(sig) & np.isfinite(ret5)
    mask = mask & (mask.sum(axis=1) >= 30).to_numpy()[:, None]

    out = sig.where(mask).astype('float64')
    return out
