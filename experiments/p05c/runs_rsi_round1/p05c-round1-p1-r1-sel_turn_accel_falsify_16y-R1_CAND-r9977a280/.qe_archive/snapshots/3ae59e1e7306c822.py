import numpy as np
import pandas as pd


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Short-term turnover acceleration: MA5(turn) / MA20(turn).

    Assigned direction +1: rising turnover predicts HIGHER 5-day returns.
    Strictly causal: rolling means use only past-and-current data.
    Masked to the active universe (in_csi500 == 1 & tradable == 1);
    inactive cells are NaN.
    """
    turn = d["turn"]
    mask = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    t = turn.where(mask)

    ma5 = t.rolling(5, min_periods=3).mean()
    ma20 = t.rolling(20, min_periods=10).mean()

    accel = ma5 / ma20
    # guard against degenerate near-zero denominators
    accel = accel.replace([np.inf, -np.inf], np.nan)

    return accel.where(mask)
