"""Low-turnover + momentum additive signal in dynamic CSI 500.

compute(d) -> one aligned float64 dates x securities DataFrame.
All inputs are causal (data up to and including date t).
"""
import numpy as np
import pandas as pd

ROLE = "legA"  # one of: legA, legB, add, interaction


def _zscore(df):
    """Cross-sectional z-score within the current active cross-section."""
    mu = df.mean(axis=1)
    sd = df.std(axis=1, ddof=0)
    return df.sub(mu, axis=0).div(sd.replace(0.0, np.nan), axis=0)


def _legs(d):
    """Build the two matched legs on a common mask.

    Returns (legA, legB, mask) where mask is the common active cross-section
    requiring both legs' history and non-missing inputs.
    """
    close = d["hfq_close"].astype("float64")
    turn = d["turn"].astype("float64")

    # Common mask: dynamic CSI500 membership AND tradable, current active cross-section.
    active = (d["in_csi500"] == 1) & (d["tradable"] == 1)

    # Leg A: low turnover -> negative z-score of 60-day mean turnover.
    turn60 = turn.rolling(60, min_periods=60).mean()
    # Leg B: 5-day momentum -> z-score of 5-day formation return.
    mom5 = close.pct_change(5, fill_method=None)

    # Common mask requires both legs' inputs to be present (same history/missingness).
    mask = active & turn60.notna() & mom5.notna()

    legA = _zscore(turn60.where(mask)).where(mask) * -1.0
    legB = _zscore(mom5.where(mask)).where(mask)
    return legA, legB, mask


def compute(d):
    legA, legB, mask = _legs(d)

    if ROLE == "legA":
        out = legA
    elif ROLE == "legB":
        out = legB
    elif ROLE == "add":
        out = 0.5 * legA + 0.5 * legB
    elif ROLE == "interaction":
        prod = _zscore((legA * legB).where(mask)).where(mask)
        out = 0.5 * legA + 0.5 * legB + prod
    else:
        raise ValueError("unknown role: %s" % ROLE)

    out = out.where(mask)
    out = out.astype("float64")
    out.index = d["hfq_close"].index
    out.columns = d["hfq_close"].columns
    return out
