"""CSI500 low-turnover index-enhancement signal (direction +1). Causal: past-only windows, cross-sectional ranks, no full-sample stats."""
import numpy as np
import pandas as pd

W_LOWTURN, W_SKIPMOM, W_LOWVOL = 0.5, 0.5, 0.0
SMOOTH = 20

def _mask(d):
    return (d["in_csi500"] == 1) & (d["tradable"] == 1)

def _leg_lowturn(d):
    t = d["turn"].where(_mask(d))
    return -t.rolling(60, min_periods=40).mean()

def _leg_skipmom(d):
    c = d["hfq_close"].where(_mask(d))
    return c.shift(20) / c.shift(230) - 1.0

def _leg_lowvol(d):
    c = d["hfq_close"].where(_mask(d))
    r = np.log(c).diff()
    return -r.rolling(60, min_periods=40).std()

def _rank01(x):
    return x.rank(axis=1, pct=True)

def compute(d: dict) -> pd.DataFrame:
    legs = []
    ws = []
    for w, fn in ((W_LOWTURN, _leg_lowturn), (W_SKIPMOM, _leg_skipmom), (W_LOWVOL, _leg_lowvol)):
        if w > 0:
            legs.append(_rank01(fn(d)) * w)
            ws.append(w)
    s = sum(legs)
    wsum = sum(legs[i].notna() * ws[i] for i in range(len(legs)))
    score = s / wsum.where(wsum > 0)
    score = score.rolling(SMOOTH, min_periods=10).mean()
    return score.where(_mask(d))
