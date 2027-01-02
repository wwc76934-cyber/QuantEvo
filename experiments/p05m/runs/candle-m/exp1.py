import numpy as np
import pandas as pd


def compute(d):
    o = d['hfq_open']
    c = d['hfq_close']
    mask = (d['in_csi500'] == 1) & (d['tradable'] == 1)
    mask &= np.isfinite(o) & np.isfinite(c) & (o > 0) & (c > 0)
    s = c / o - 1.0
    s = s.where(mask)
    s = s.astype('float64')
    s = s.where(s.notna().sum(axis=1) >= 40, np.nan)
    return s
