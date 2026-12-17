import numpy as np
import pandas as pd


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Turnover acceleration: ma5(turn) / ma20(turn), strictly causal.

    Direction +1 hypothesis: rising short-term turnover (relative to its own
    20-day level) predicts HIGHER 5-day forward returns in CSI500.

    Causality: rolling(5)/rolling(20) means at date t use only data up to t.
    No shifts, no full-sample normalization. Cells outside the active universe
    (in_csi500 != 1 or tradable != 1) are set to NaN.
    """
    turn = d["turn"]
    ma5 = turn.rolling(5, min_periods=5).mean()
    ma20 = turn.rolling(20, min_periods=20).mean()
    accel = ma5 / ma20

    mask = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    accel = accel.where(mask & np.isfinite(accel) & (ma20 > 0))
    return accel
