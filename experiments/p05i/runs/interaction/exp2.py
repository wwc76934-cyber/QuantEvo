"""Momentum leg (legB) in dynamic CSI 500 — independent implementation.

compute(d) -> one aligned float64 dates x securities DataFrame.
Causal: uses data up to and including date t only.
"""
import numpy as np
import pandas as pd

ROLE = "legB"


def compute(d):
    close = d["hfq_close"].astype("float64")
    turn = d["turn"].astype("float64")

    # --- common active cross-section (dynamic CSI500, tradable) ---
    active = (d["in_csi500"] == 1) & (d["tradable"] == 1)

    # --- leg B: 5-day formation return (momentum) ---
    # explicit shift-based return, causal, no fill
    prev = close.shift(5)
    mom5 = close / prev - 1.0

    # --- leg A input needed only for the common mask (same history/missingness) ---
    turn60 = turn.rolling(window=60, min_periods=60).mean()

    mask = active & mom5.notna() & turn60.notna()

    # cross-sectional z-score of momentum within the common mask
    x = mom5.where(mask)
    mu = x.mean(axis=1)
    sd = x.std(axis=1, ddof=0).replace(0.0, np.nan)
    legB = x.sub(mu, axis=0).div(sd, axis=0)

    out = legB.where(mask).astype("float64")
    out.index = close.index
    out.columns = close.columns
    return out
