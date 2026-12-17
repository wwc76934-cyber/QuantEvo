import numpy as np
import pandas as pd


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Turnover acceleration: ma5(turn) / ma20(turn).

    Direction +1 hypothesis: rising short-term turnover (acceleration) predicts
    HIGHER 5-day forward returns in CSI500.

    Causality: rolling means use only data up to and including date t (no shifts).
    Universe mask: in_csi500 == 1 & tradable == 1, else NaN.
    """
    turn = d["turn"]
    in_u = d["in_csi500"]
    trad = d["tradable"]

    ma5 = turn.rolling(5, min_periods=5).mean()
    ma20 = turn.rolling(20, min_periods=20).mean()

    with np.errstate(divide="ignore", invalid="ignore"):
        fac = ma5 / ma20
    fac = fac.replace([np.inf, -np.inf], np.nan)

    mask = (in_u == 1) & (trad == 1)
    fac = fac.where(mask)
    return fac
