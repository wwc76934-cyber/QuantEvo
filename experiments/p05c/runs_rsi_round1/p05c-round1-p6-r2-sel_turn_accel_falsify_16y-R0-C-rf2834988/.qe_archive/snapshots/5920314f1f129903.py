import numpy as np
import pandas as pd


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    turn = d["turn"]
    ma5 = turn.rolling(5, min_periods=5).mean()
    ma60 = turn.rolling(60, min_periods=60).mean()
    acc = ma5 / ma60
    acc = acc.where(ma60 > 1e-8).clip(lower=0.0, upper=10.0)
    mask = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    return acc.where(mask)
