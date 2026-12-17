import numpy as np
import pandas as pd


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Turnover acceleration: SMA5(turn) / SMA20(turn), causal, CSI500 active universe.

    Direction +1 hypothesis: rising short-term turnover relative to its own
    20-day baseline predicts HIGHER 5-day forward open-to-open returns.
    Strictly backward-looking: rolling means use only data up to and including t.
    """
    turn = d["turn"]
    active = (d["in_csi500"] == 1) & (d["tradable"] == 1)

    t = turn.where(active & (turn > 0))

    short = t.rolling(5, min_periods=3).mean()
    long = t.rolling(20, min_periods=10).mean()

    accel = short / long
    return accel.where(active)
