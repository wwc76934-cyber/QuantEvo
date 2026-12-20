"""Primary signal: short-horizon (5-day) reversal on dynamic CSI 500.

signal = -ret5, ret5 = hfq_close / hfq_close.shift(5) - 1  (adjusted close).
Causal, vectorized, as-of t only. Missing values preserved as NaN.
"""
import numpy as np
import pandas as pd


def compute(d):
    close = d["hfq_close"].astype("float64")
    # 5-session simple return, no filling of missing prices
    ret5 = close.pct_change(5, fill_method=None)
    sig = -ret5
    # restrict to current active cross section; NaN elsewhere
    active = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    sig = sig.where(active)
    sig = sig.replace([np.inf, -np.inf], np.nan)
    return sig.astype("float64")
