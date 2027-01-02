import numpy as np
import pandas as pd


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Turnover acceleration v1: MA5(turn) / MA20(turn).

    Causal: rolling means use only past+current data (no shifts, no
    full-sample normalization). Masked to the active CSI500 tradable
    universe; inactive/invalid cells are NaN.
    """
    turn = d["turn"]
    in_u = d["in_csi500"]
    trad = d["tradable"]

    ma5 = turn.rolling(5, min_periods=3).mean()
    ma20 = turn.rolling(20, min_periods=10).mean()

    accel = ma5 / ma20
    accel = accel.replace([np.inf, -np.inf], np.nan)

    mask = (in_u == 1) & (trad == 1) & turn.notna() & ma20.notna()
    out = accel.where(mask)
    return out
