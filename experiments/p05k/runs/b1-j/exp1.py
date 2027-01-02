import numpy as np
import pandas as pd


def compute(d):
    op = d["hfq_open"].astype("float64")
    cl = d["hfq_close"].astype("float64")
    active = (d["in_csi500"].astype("float64") == 1) & (d["tradable"].astype("float64") == 1)

    # causal overnight gap: open_t / close_{t-1} - 1
    prev_close = cl.shift(1)
    gap = op / prev_close - 1.0

    # ret5 nuisance: 5-session close-to-close return, no fill
    ret5 = cl.pct_change(5, fill_method=None)

    mask = active & np.isfinite(gap) & np.isfinite(ret5)
    mask = mask & (mask.sum(axis=1).to_frame().values >= 30)

    sig = gap.where(mask)
    return sig.astype("float64")
