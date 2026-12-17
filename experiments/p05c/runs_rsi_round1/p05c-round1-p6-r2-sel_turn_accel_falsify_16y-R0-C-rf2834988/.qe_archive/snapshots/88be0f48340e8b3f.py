import numpy as np
import pandas as pd


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Turnover acceleration: ma5(turn) / ma20(turn), direction +1.

    Strictly causal: uses only past turnover data (rolling windows ending at t).
    Masked to the active universe (in_csi500 == 1 & tradable == 1); NaN elsewhere.
    """
    turn = d["turn"]

    ma5 = turn.rolling(5, min_periods=5).mean()
    ma20 = turn.rolling(20, min_periods=20).mean()

    acc = ma5 / ma20
    # Guard against degenerate zero/absurd denominators (long-suspended names).
    acc = acc.where(ma20 > 1e-8)
    # Cap extreme spikes (e.g. resumption after suspension) to keep cross-section stable.
    acc = acc.clip(lower=0.0, upper=10.0)

    mask = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    acc = acc.where(mask)

    return acc
