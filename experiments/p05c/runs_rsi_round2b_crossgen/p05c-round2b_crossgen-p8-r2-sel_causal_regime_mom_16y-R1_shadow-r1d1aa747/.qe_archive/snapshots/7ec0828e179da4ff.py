"""V0: Unconditional medium-term skip momentum (baseline). mom = close.shift(20)/close.shift(120)-1."""
import numpy as np
import pandas as pd


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    c = d["hfq_close"]
    mom = c.shift(20) / c.shift(120) - 1
    mask = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    return mom.where(mask)
