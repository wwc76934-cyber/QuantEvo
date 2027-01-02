# Tier 4: Value (1/pb_mrq) + Low-Volatility (60d realized vol) composite, direction +1
# Causal: vol60 uses only past returns (rolling window ending at t); bp uses PIT pb_mrq at t.
import numpy as np
import pandas as pd

MODE = "composite"  # composite | value | lowvol


def _universe(d):
    return (d["in_csi500"] == 1) & (d["tradable"] == 1)


def _legs(d):
    univ = _universe(d)
    # Leg A: book-to-price (cheap => high score). Guard pb<=0 -> NaN.
    pb = d["pb_mrq"].where(d["pb_mrq"] > 0)
    bp = 1.0 / pb
    # Leg B: low realized volatility => negative 60d std of daily returns (past data only)
    ret = d["hfq_close"].pct_change(fill_method=None)
    vol60 = ret.rolling(60, min_periods=40).std()
    lowvol = -vol60
    return bp, lowvol, univ


def compute(d):
    bp, lowvol, univ = _legs(d)
    if MODE == "value":
        f = bp
    elif MODE == "lowvol":
        f = lowvol
    else:
        rb = bp.rank(axis=1, pct=True)
        rl = lowvol.rank(axis=1, pct=True)
        f = 0.5 * rb + 0.5 * rl
    return f.where(univ)
