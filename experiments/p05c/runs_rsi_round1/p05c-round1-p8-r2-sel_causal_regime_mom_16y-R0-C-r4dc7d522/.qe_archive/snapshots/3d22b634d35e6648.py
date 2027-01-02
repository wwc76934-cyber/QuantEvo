"""V1: Unconditional medium-term skip-momentum (close.shift(20)/close.shift(120)-1), direction +1."""
import numpy as np
import pandas as pd


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    close = d["hfq_close"]
    mom = close.shift(20) / close.shift(120) - 1.0
    active = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    return mom.where(active)
