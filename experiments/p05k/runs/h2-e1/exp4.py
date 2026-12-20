import numpy as np
import pandas as pd

def compute(d):
    close = d['hfq_close'].astype('float64')
    high = d['hfq_high'].astype('float64')
    low = d['hfq_low'].astype('float64')
    active = (d['in_csi500'] == 1) & (d['tradable'] == 1)
    rng = high - low
    loc = (close - low) / rng.where(rng > 0) - 0.5
    loc = loc.where(active)
    F = loc.rolling(5, min_periods=5).mean()
    ret5 = close.pct_change(5, fill_method=None)
    mask = active & np.isfinite(F) & np.isfinite(ret5)
    F = F.where(mask)
    F = F.where(F.notna().sum(axis=1) >= 30, other=np.nan)
    return F.astype('float64')
