import numpy as np
import pandas as pd


def compute(d):
    op = d["hfq_open"]
    cl = d["hfq_close"]
    mask = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    prev_cl = cl.shift(1)
    gap = op / prev_cl - 1.0
    sig = -gap
    sig = sig.where(mask)
    sig = sig.replace([np.inf, -np.inf], np.nan)
    return sig.astype("float64")
