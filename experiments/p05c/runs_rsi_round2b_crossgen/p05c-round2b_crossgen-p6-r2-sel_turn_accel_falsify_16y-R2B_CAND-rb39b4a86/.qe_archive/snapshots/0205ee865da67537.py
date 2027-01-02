"""Turnover acceleration factor: turn.rolling(5).mean() / turn.rolling(20).mean().

Assigned direction +1: rising short-term turnover (5d mean above 20d mean)
hypothesized to predict HIGHER 5-day forward returns in CSI500.

Strictly causal: rolling means use only past/current data; no shifts, no
full-sample normalization. Masked to the active universe (in_csi500 == 1 and
tradable == 1); inactive cells are NaN.
"""

import numpy as np
import pandas as pd


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    turn = d["turn"]
    univ = (d["in_csi500"] == 1) & (d["tradable"] == 1)

    t = turn.where(univ)

    ma5 = t.rolling(5, min_periods=3).mean()
    ma20 = t.rolling(20, min_periods=10).mean()

    acc = ma5 / ma20.replace(0.0, np.nan)

    # Fixed-constant clip (not sample-dependent) to tame new-listing spikes
    # where ma20 is near zero; rank ordering below the cap is unchanged.
    acc = acc.clip(lower=0.0, upper=10.0)

    return acc.where(univ)
