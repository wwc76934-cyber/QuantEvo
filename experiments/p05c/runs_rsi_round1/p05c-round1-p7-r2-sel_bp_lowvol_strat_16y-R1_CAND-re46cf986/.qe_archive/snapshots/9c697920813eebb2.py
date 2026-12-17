import numpy as np
import pandas as pd


def compute(d):
    """Standalone Low-Vol leg: -rank(60d realized vol of daily returns).

    Direction +1: LOW volatility scores HIGH. Causal rolling window (min 40/60 obs),
    masked to CSI500-tradable universe.
    """
    mask = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    ret = d["hfq_close"].pct_change(fill_method=None)
    vol = ret.rolling(60, min_periods=40).std().where(mask)
    return (-vol).rank(axis=1, pct=True).where(mask)
