"""V1: hard gate - mom only when causal mvol252 <= its causal expanding median."""
import numpy as np
import pandas as pd

def compute(d):
    close = d["hfq_close"]
    ret = close / close.shift(1) - 1
    mask = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    mkt = ret.where(mask).mean(axis=1)
    mv = mkt.rolling(252, min_periods=60).std()
    low_vol = (mv <= mv.expanding(min_periods=60).median()).fillna(False).to_numpy()[:, None]
    mom = close.shift(20) / close.shift(120) - 1
    return mom.where(mask & np.broadcast_to(low_vol, mask.shape))
