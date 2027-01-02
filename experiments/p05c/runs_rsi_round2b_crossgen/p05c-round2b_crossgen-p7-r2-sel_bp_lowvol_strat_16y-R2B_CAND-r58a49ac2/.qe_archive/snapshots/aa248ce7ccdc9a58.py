# Standalone value leg: book-to-price 1/pb_mrq, direction +1
import numpy as np
import pandas as pd

MODE = "lowvol"


def _universe(d):
    return (d["in_csi500"] == 1) & (d["tradable"] == 1)


def _legs(d):
    univ = _universe(d)
    pb = d["pb_mrq"].where(d["pb_mrq"] > 0)
    bp = 1.0 / pb
    ret = d["hfq_close"].pct_change(fill_method=None)
    vol60 = ret.rolling(60, min_periods=40).std()
    lowvol = -vol60
    return bp, lowvol, univ


def compute(d):
    bp, lowvol, univ = _legs(d)
    f = bp if MODE == "value" else lowvol
    return f.where(univ)
