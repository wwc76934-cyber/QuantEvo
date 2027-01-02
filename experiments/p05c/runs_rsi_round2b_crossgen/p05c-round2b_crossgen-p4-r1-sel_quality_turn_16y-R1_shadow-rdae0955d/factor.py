import numpy as np
import pandas as pd


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """qturn_v1: PIT quality interaction with low_turn60 (direction +1).

    signal = rank(-turn60) * (0.5 + mean rank of roe, gross_margin, cfo_per_share)
    Strictly causal: past-only rolling turnover, same-date PIT fundamentals.
    Masked to active universe (in_csi500 == 1 & tradable == 1).
    """
    turn60 = d["turn"].rolling(60, min_periods=20).mean()
    low_turn = (-turn60).rank(axis=1, pct=True)

    q = (
        d["roe"].rank(axis=1, pct=True)
        + d["gross_margin"].rank(axis=1, pct=True)
        + d["cfo_per_share"].rank(axis=1, pct=True)
    ) / 3.0

    sig = low_turn * (0.5 + q)
    mask = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    return sig.where(mask & low_turn.notna())
