import numpy as np
import pandas as pd


def compute(d):
    # Challenge: same sign convention, but on the intraday (open->close)
    # return of the gap day instead of the overnight gap.
    op = d["hfq_open"]
    cl = d["hfq_close"]
    mask = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    intraday = cl / op - 1.0
    sig = -intraday
    sig = sig.where(mask)
    sig = sig.replace([np.inf, -np.inf], np.nan)
    return sig.astype("float64")
