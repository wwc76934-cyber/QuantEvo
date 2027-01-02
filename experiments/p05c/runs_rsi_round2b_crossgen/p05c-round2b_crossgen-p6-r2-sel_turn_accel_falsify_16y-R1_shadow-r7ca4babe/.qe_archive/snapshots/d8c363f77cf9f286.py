import numpy as np
import pandas as pd


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Turnover acceleration: MA5(turn) / MA20(turn), direction +1.

    Strictly causal: rolling means use only past/current observations.
    Masked to the active universe (in_csi500 == 1 & tradable == 1);
    inactive cells are NaN.
    """
    turn = d["turn"]
    univ = (d["in_csi500"] == 1) & (d["tradable"] == 1)

    ma5 = turn.rolling(5, min_periods=3).mean()
    ma20 = turn.rolling(20, min_periods=10).mean()

    acc = ma5 / ma20
    acc = acc.replace([np.inf, -np.inf], np.nan)

    return acc.where(univ)
