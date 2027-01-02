"""Additive primary (add): equal-weight low-turnover + momentum in dynamic CSI 500.

Independent implementation: builds the two legs from raw fields, standardizes
each within the common active cross-section, and sums with equal weights.
compute(d) -> one aligned float64 dates x securities DataFrame.
Causal: uses data up to and including date t only.
"""
import numpy as np
import pandas as pd

ROLE = "add"


def _cs_z(frame):
    """Cross-sectional z-score (ddof=0) along columns, row-wise."""
    m = frame.mean(axis=1)
    s = frame.std(axis=1, ddof=0)
    s = s.mask(s == 0.0)
    return frame.sub(m, axis=0).div(s, axis=0)


def compute(d):
    close = d["hfq_close"].astype("float64")
    turn = d["turn"].astype("float64")

    # Common active cross-section: dynamic CSI500 membership AND tradable.
    active = (d["in_csi500"] == 1) & (d["tradable"] == 1)

    # Leg A input: 60-day mean turnover (causal rolling mean).
    turn60 = turn.rolling(60, min_periods=60).mean()
    # Leg B input: 5-day formation return (causal pct_change, no fill).
    mom5 = close.pct_change(5, fill_method=None)

    # Common mask: same history requirement and same missingness for both legs.
    mask = active & turn60.notna() & mom5.notna()

    # Standardize each leg within the common mask, then equal-weight sum.
    legA = -_cs_z(turn60.where(mask)).where(mask)
    legB = _cs_z(mom5.where(mask)).where(mask)

    out = (0.5 * legA + 0.5 * legB).where(mask).astype("float64")
    out.index = close.index
    out.columns = close.columns
    return out
