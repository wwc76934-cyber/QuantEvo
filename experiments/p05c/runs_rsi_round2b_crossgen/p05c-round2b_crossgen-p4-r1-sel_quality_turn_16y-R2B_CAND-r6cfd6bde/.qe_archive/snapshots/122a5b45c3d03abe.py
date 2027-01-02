import numpy as np
import pandas as pd


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Standalone reference: low_turn60 = negative 60d mean daily turnover (direction +1)."""
    turn = d["turn"]
    univ = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    t60 = turn.rolling(60, min_periods=30).mean()
    f = -t60
    return f.where(univ)
