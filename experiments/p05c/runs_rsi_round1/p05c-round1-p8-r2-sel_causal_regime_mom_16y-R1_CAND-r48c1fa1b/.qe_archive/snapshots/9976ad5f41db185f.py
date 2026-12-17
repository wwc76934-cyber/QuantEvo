import numpy as np
import pandas as pd


def _universe_mask(d: dict) -> pd.DataFrame:
    return (d["in_csi500"] == 1) & (d["tradable"] == 1)


def compute(d: dict) -> pd.DataFrame:
    """
    H1 baseline: unconditional medium-term skip-momentum (direction +1).
    mom_t = close[t-20] / close[t-120] - 1  (20-day skip, 100-day formation window)
    Strictly causal: only shift(+k) past prices. Masked to active universe.
    """
    close = d["hfq_close"]
    mom = close.shift(20) / close.shift(120) - 1.0
    return mom.where(_universe_mask(d))
