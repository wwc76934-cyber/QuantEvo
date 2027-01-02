import pandas as pd
import numpy as np


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Standalone low_turn60: negative 60-day mean turnover (direction +1)."""
    turn = d["turn"]
    valid = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    t = turn.where(valid)
    lt = -(t.rolling(60, min_periods=20).mean())
    return lt.where(valid)
